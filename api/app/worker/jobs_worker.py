import csv
import logging
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from io import BytesIO, StringIO
from pathlib import Path
from typing import Dict, Any, List, Tuple

import httpx
from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader
from pptx import Presentation

from app.core.config import (
    AUTOPROCESS_BATCH,
    AUTOPROCESS_ENABLED,
    AUTOPROCESS_SCAN_SECONDS,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    EMBED_BATCH_SIZE,
    JOBS_WORKER_POLL_SECONDS,
    LLM_EMBED_DIM,
    LLM_PROVIDER,
    LOG_LEVEL,
    MAX_CHUNKS,
    MAX_TEXT_BYTES,
    PDF_MAX_BYTES,
    PDF_TIMEOUT_SECONDS,
    SUPABASE_SERVICE_ROLE_KEY,
    SUPABASE_URL,
)
from app.core.jobs_store import enqueue_job, pop_job
from app.core.logging import configure_logging
from app.repositories import chunks_store, documents_store, jobs_store
from app.services.llm_service import LLMService

log = logging.getLogger("article_saas.jobs_worker")


class JobExecutionError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _safe_error_message(value: str) -> str:
    cleaned = value.replace("\n", " ").replace("\r", " ").strip()
    return cleaned[:200]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _meta(job_payload: Dict[str, Any]) -> Dict[str, Any]:
    meta = job_payload.get("_meta")
    return meta if isinstance(meta, dict) else {}


def _normalize_text(value: str) -> str:
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n")]
    out: List[str] = []
    blank = False
    for line in lines:
        if line == "":
            if not blank:
                out.append("")
            blank = True
        else:
            out.append(line)
            blank = False
    return "\n".join(out).strip()


def _chunk_text(value: str, *, chunk_size: int, overlap: int) -> List[str]:
    if chunk_size <= 0:
        return [value]
    overlap = max(0, min(overlap, chunk_size - 1))
    step = max(1, chunk_size - overlap)
    chunks: List[str] = []
    idx = 0
    while idx < len(value):
        chunk = value[idx : idx + chunk_size]
        chunks.append(chunk)
        if len(chunks) > MAX_CHUNKS:
            raise JobExecutionError("too_many_chunks", "chunk limit exceeded")
        idx += step
    return chunks


def _vector_literal(vec: List[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in vec) + "]"


def _embed_batches(chunks: List[str]) -> Tuple[List[List[float]], int]:
    service = LLMService()
    vectors: List[List[float]] = []
    dim = LLM_EMBED_DIM
    if not chunks:
        return vectors, dim
    for i in range(0, len(chunks), max(1, EMBED_BATCH_SIZE)):
        batch = chunks[i : i + max(1, EMBED_BATCH_SIZE)]
        batch_vectors, batch_dim = service.generate_embeddings(batch)
        if batch_vectors and len(batch_vectors) != len(batch):
            raise JobExecutionError("embed_count_mismatch", "embeddings count mismatch")
        dim = batch_dim or dim
        if dim != LLM_EMBED_DIM:
            raise JobExecutionError("embed_dim_mismatch", "embedding dimension mismatch")
        vectors.extend(batch_vectors)
    return vectors, dim


def _download_file_bytes(storage_bucket: str, storage_path: str) -> bytes:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise JobExecutionError("missing_storage_config", "missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY")

    url = f"{SUPABASE_URL.rstrip('/')}/storage/v1/object/{storage_bucket}/{storage_path}"
    headers = {
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
    }
    timeout = httpx.Timeout(PDF_TIMEOUT_SECONDS)

    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        resp = client.get(url, headers=headers)

    if resp.status_code >= 400:
        raise JobExecutionError("storage_download_failed", f"storage download failed status={resp.status_code}")

    content_length = resp.headers.get("content-length")
    if content_length:
        try:
            length = int(content_length)
            if length > PDF_MAX_BYTES:
                raise JobExecutionError("file_too_large", "file exceeds size limit")
        except ValueError:
            pass

    data = resp.content
    if len(data) > PDF_MAX_BYTES:
        raise JobExecutionError("file_too_large", "file exceeds size limit")

    return data


def _get_extension(storage_path: str | None, original_filename: str | None) -> str:
    for value in (original_filename or "", storage_path or ""):
        if "." in value:
            return value.rsplit(".", 1)[-1].lower()
    return ""


def _decode_text(data: bytes) -> Tuple[str, str, List[str]]:
    warnings: List[str] = []
    for enc in ("utf-8", "utf-16", "utf-16-le", "utf-16-be"):
        try:
            return data.decode(enc), enc, warnings
        except UnicodeDecodeError:
            continue
    try:
        text = data.decode("latin-1")
        warnings.append("encoding_fallback_latin1")
        return text, "latin-1", warnings
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
        warnings.append("encoding_replacement")
        return text, "utf-8", warnings


def _extract_text_plain(data: bytes, *, fmt: str) -> Tuple[str, Dict[str, Any]]:
    text, encoding, warnings = _decode_text(data)
    content_text = _normalize_text(text)
    meta = {
        "method": "plain",
        "format": fmt,
        "encoding": encoding,
        "warnings": warnings,
    }
    if not content_text:
        meta["warnings"].append("text_empty")
    return content_text, meta


def _extract_pdf_text(data: bytes) -> Tuple[str, Dict[str, Any]]:
    stripped = data.lstrip()[:4]
    if stripped != b"%PDF":
        raise JobExecutionError("not_pdf", "downloaded file is not a PDF")
    try:
        reader = PdfReader(BytesIO(data))
    except Exception as exc:
        raise JobExecutionError("pdf_parse_failed", "failed to parse pdf") from exc

    page_texts: List[str] = []
    warnings: List[str] = []
    for idx, page in enumerate(reader.pages):
        raw = page.extract_text() or ""
        normalized = _normalize_text(raw)
        if not normalized:
            warnings.append(f"page_{idx + 1}_no_text")
        page_texts.append(normalized)

    content_text = "\n\n".join([text for text in page_texts if text])
    if not content_text:
        warnings.append("pdf_no_text")

    meta = {
        "pages_count": len(reader.pages),
        "method": "pypdf",
        "warnings": warnings,
    }
    return content_text, meta


def _extract_docx_text(data: bytes) -> Tuple[str, Dict[str, Any]]:
    try:
        doc = Document(BytesIO(data))
    except Exception as exc:
        raise JobExecutionError("docx_parse_failed", "failed to parse docx") from exc

    parts: List[str] = []
    warnings: List[str] = []
    paragraphs = 0
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)
            paragraphs += 1

    tables = 0
    for table in doc.tables:
        tables += 1
        for row in table.rows:
            row_text = "\t".join(cell.text.strip() for cell in row.cells)
            if row_text:
                parts.append(row_text)

    content_text = _normalize_text("\n".join(parts))
    if not content_text:
        warnings.append("docx_no_text")
    return content_text, {
        "method": "python-docx",
        "paragraphs": paragraphs,
        "tables": tables,
        "warnings": warnings,
    }


def _extract_pptx_text(data: bytes) -> Tuple[str, Dict[str, Any]]:
    try:
        prs = Presentation(BytesIO(data))
    except Exception as exc:
        raise JobExecutionError("pptx_parse_failed", "failed to parse pptx") from exc

    parts: List[str] = []
    warnings: List[str] = []
    slide_count = len(prs.slides)
    for idx, slide in enumerate(prs.slides, start=1):
        slide_parts: List[str] = []
        for shape in slide.shapes:
            text = getattr(shape, "text", "")
            if text:
                slide_parts.append(text)
        if slide_parts:
            parts.append(f"--- slide {idx} ---\n" + "\n".join(slide_parts))
        else:
            warnings.append(f"slide_{idx}_no_text")

    content_text = _normalize_text("\n\n".join(parts))
    if not content_text:
        warnings.append("pptx_no_text")
    return content_text, {
        "method": "python-pptx",
        "slides": slide_count,
        "warnings": warnings,
    }


def _extract_xlsx_text(data: bytes) -> Tuple[str, Dict[str, Any]]:
    try:
        wb = load_workbook(BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        raise JobExecutionError("xlsx_parse_failed", "failed to parse xlsx") from exc

    parts: List[str] = []
    warnings: List[str] = []
    sheets_meta: List[Dict[str, Any]] = []
    total_rows = 0
    total_cells = 0
    for ws in wb.worksheets:
        output = StringIO()
        writer = csv.writer(output)
        row_count = 0
        max_cols = 0
        cell_count = 0
        for row in ws.iter_rows(values_only=True):
            row_count += 1
            values = ["" if cell is None else str(cell) for cell in row]
            max_cols = max(max_cols, len(values))
            cell_count += len(values)
            writer.writerow(values)
        csv_text = output.getvalue().strip()
        output.close()
        if csv_text:
            parts.append(f"--- sheet: {ws.title} ---\n{csv_text}")
        else:
            warnings.append(f"sheet_{ws.title}_empty")
        sheets_meta.append(
            {
                "name": ws.title,
                "rows": row_count,
                "cols": max_cols,
                "cells": cell_count,
            }
        )
        total_rows += row_count
        total_cells += cell_count

    content_text = _normalize_text("\n\n".join(parts))
    if not content_text:
        warnings.append("xlsx_no_text")
    return content_text, {
        "method": "openpyxl",
        "sheets_count": len(wb.worksheets),
        "sheets": sheets_meta,
        "rows_total": total_rows,
        "cells_total": total_cells,
        "warnings": warnings,
    }


def _convert_with_libreoffice(data: bytes, input_ext: str, output_ext: str) -> bytes:
    soffice = shutil.which("soffice")
    if not soffice:
        raise JobExecutionError("converter_unavailable", "libreoffice not installed")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        in_path = tmp_path / f"input.{input_ext}"
        out_dir = tmp_path / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        in_path.write_bytes(data)

        cmd = [
            soffice,
            "--headless",
            "--convert-to",
            output_ext,
            "--outdir",
            str(out_dir),
            str(in_path),
        ]
        try:
            subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=PDF_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired as exc:
            raise JobExecutionError("converter_timeout", "libreoffice conversion timeout") from exc
        except subprocess.CalledProcessError as exc:
            raise JobExecutionError("converter_failed", "libreoffice conversion failed") from exc

        outputs = list(out_dir.glob(f"*.{output_ext}"))
        if not outputs:
            outputs = list(out_dir.glob(f"*.{output_ext.lower()}"))
        if not outputs:
            raise JobExecutionError("converter_failed", "converted file not found")
        return outputs[0].read_bytes()


def _extract_by_extension(data: bytes, ext: str) -> Tuple[str, Dict[str, Any]]:
    ext = (ext or "").lower()
    meta: Dict[str, Any] = {"source_format": ext, "warnings": []}

    convert_map = {
        "xls": "xlsx",
        "ods": "xlsx",
        "odt": "docx",
        "ppt": "pptx",
        "odp": "pptx",
    }
    if ext in convert_map:
        target_ext = convert_map[ext]
        converted = _convert_with_libreoffice(data, ext, target_ext)
        meta["converted_from"] = ext
        meta["converted_to"] = target_ext
        meta["conversion_method"] = "libreoffice"
        data = converted
        ext = target_ext

    if ext == "pdf":
        content_text, detail = _extract_pdf_text(data)
    elif ext in ("txt", "csv", "tsv", "md", "json", "html"):
        content_text, detail = _extract_text_plain(data, fmt=ext)
    elif ext == "docx":
        content_text, detail = _extract_docx_text(data)
    elif ext == "pptx":
        content_text, detail = _extract_pptx_text(data)
    elif ext == "xlsx":
        content_text, detail = _extract_xlsx_text(data)
    else:
        raise JobExecutionError("unsupported_type", f"unsupported file type: {ext}")

    warnings = list(meta.get("warnings") or [])
    warnings.extend(detail.get("warnings") or [])
    meta.update(detail)
    meta["warnings"] = warnings
    return content_text, meta


def _execute_document_ingest(job: Dict[str, Any]) -> None:
    payload = job.get("payload") or {}
    inner = payload.get("payload") or {}
    document_id = str(inner.get("document_id") or "")
    user_id = str(job.get("user_id") or "")

    if not document_id or not user_id:
        raise JobExecutionError("invalid_payload", "missing document_id or user_id")

    proc = documents_store.get_for_processing(user_id, document_id) or {}
    storage_bucket = inner.get("storage_bucket") or proc.get("storage_bucket")
    storage_path = inner.get("storage_path") or proc.get("storage_path")

    if not storage_bucket or not storage_path:
        raise JobExecutionError("missing_storage_path", "missing storage_bucket or storage_path")

    data = _download_file_bytes(str(storage_bucket), str(storage_path))
    ext = _get_extension(storage_path, proc.get("upload_original_filename"))
    if not ext:
        raise JobExecutionError("missing_extension", "file extension not found")

    content_text, meta = _extract_by_extension(data, ext)

    meta.update(
        {
            "bytes": len(data),
            "mime_type": proc.get("upload_mime_type"),
            "original_filename": proc.get("upload_original_filename"),
            "storage_bucket": storage_bucket,
            "storage_path": storage_path,
        }
    )

    documents_store.update_result(
        user_id,
        document_id,
        content_text=content_text,
        metadata=meta,
        error=None,
    )

    log.info(
        "job_type=document_ingest document_id=%s format=%s warnings=%s bytes=%s",
        document_id,
        meta.get("source_format"),
        len(meta.get("warnings") or []),
        meta.get("bytes"),
    )


def _execute_document_embed(job: Dict[str, Any]) -> None:
    payload = job.get("payload") or {}
    inner = payload.get("payload") or {}
    document_id = str(inner.get("document_id") or "")
    user_id = str(job.get("user_id") or "")

    if not document_id or not user_id:
        raise JobExecutionError("invalid_payload", "missing document_id or user_id")

    proc = documents_store.get_for_embedding(user_id, document_id) or {}
    folder_id = str(inner.get("folder_id") or proc.get("folder_id") or "")
    content_text = proc.get("content_text")

    if not folder_id:
        raise JobExecutionError("invalid_payload", "missing folder_id")
    if content_text is None:
        raise JobExecutionError("missing_content_text", "document has no content_text")
    content_text = str(content_text).strip()
    if not content_text:
        raise JobExecutionError("empty_content_text", "document content_text is empty")

    raw_bytes = len(content_text.encode("utf-8"))
    if raw_bytes > MAX_TEXT_BYTES:
        raise JobExecutionError("text_too_large", "content_text exceeds size limit")

    chunks = _chunk_text(content_text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
    vectors, dim = _embed_batches(chunks)
    if len(vectors) != len(chunks):
        raise JobExecutionError("embed_count_mismatch", "embeddings count mismatch")
    if dim != LLM_EMBED_DIM:
        raise JobExecutionError("embed_dim_mismatch", "embedding dimension mismatch")

    chunks_store.delete_document_chunks(user_id, document_id)
    insert_payload = []
    for idx, chunk in enumerate(chunks):
        insert_payload.append(
            {
                "chunk_index": idx,
                "content": chunk,
                "embedding": _vector_literal(vectors[idx]),
            }
        )
    inserted = chunks_store.insert_chunks(
        user_id=user_id,
        folder_id=folder_id,
        document_id=document_id,
        chunks=insert_payload,
    )
    documents_store.update_metadata(
        user_id,
        document_id,
        {
            "chunks_count": inserted,
            "chunk_size": CHUNK_SIZE,
            "chunk_overlap": CHUNK_OVERLAP,
            "embed_dim": dim,
            "embed_provider": LLM_PROVIDER,
            "embed_batch_size": EMBED_BATCH_SIZE,
            "embedded_at": _now_iso(),
        },
    )

    log.info(
        "job_type=document_embed document_id=%s chunks=%s bytes=%s dim=%s",
        document_id,
        inserted,
        raw_bytes,
        dim,
    )


def _execute_job(job: Dict[str, Any], attempt: int) -> None:
    job_type = job.get("type")
    if job_type == "noop":
        return
    if job_type == "document_ingest":
        _execute_document_ingest(job)
        return
    if job_type == "document_embed":
        _execute_document_embed(job)
        return
    if job_type == "fail_once":
        if attempt == 1:
            raise JobExecutionError("fail_once", "failed on first attempt")
        return
    raise JobExecutionError("unknown_type", f"unknown job type: {job_type}")


def _process_job(job_id: str) -> None:
    job = jobs_store.get_job(job_id)
    if not job:
        log.warning("job_id=%s status=missing", job_id)
        return

    payload = job.get("payload") or {}
    meta = _meta(payload)
    user_id = str(job.get("user_id") or "")

    now = _now_iso()
    attempt = int(meta.get("attempt") or 0) + 1
    max_attempts = int(meta.get("max_attempts") or 0) or 3
    meta["attempt"] = attempt
    meta["started_at"] = meta.get("started_at") or now
    payload["_meta"] = meta
    jobs_store.update_job(job_id, status="running", payload=payload, error=None)

    if job.get("type") == "document_ingest":
        document_id = str((payload.get("payload") or {}).get("document_id") or "")
        if document_id and user_id:
            jobs_store.update_document_status(user_id, document_id, "processing")
    if job.get("type") == "document_embed":
        document_id = str((payload.get("payload") or {}).get("document_id") or "")
        if document_id and user_id:
            jobs_store.update_document_status(user_id, document_id, "processing")

    try:
        _execute_job(job, attempt)
    except JobExecutionError as exc:
        message = _safe_error_message(str(exc))
        meta["error_code"] = getattr(exc, "code", "job_failed")
        meta["error_message"] = message
        meta["finished_at"] = None
        payload["_meta"] = meta

        if attempt < max_attempts:
            jobs_store.update_job(
                job_id,
                status="queued",
                payload=payload,
                error=f"{getattr(exc, 'code', 'job_failed')}: {message}",
            )
            enqueue_job(job_id)
            log.warning(
                "job_id=%s status=retrying attempt=%s max_attempts=%s error_code=%s",
                job_id,
                attempt,
                max_attempts,
                getattr(exc, "code", "job_failed"),
            )
            return
        meta["finished_at"] = _now_iso()
        payload["_meta"] = meta
        jobs_store.update_job(
            job_id,
            status="failed",
            payload=payload,
            error=f"{getattr(exc, 'code', 'job_failed')}: {message}",
        )
        if job.get("type") == "document_ingest":
            document_id = str((payload.get("payload") or {}).get("document_id") or "")
            if document_id and user_id:
                jobs_store.update_document_status(user_id, document_id, "failed")
                try:
                    documents_store.update_result(
                        user_id,
                        document_id,
                        content_text=None,
                        metadata={
                            "error_code": getattr(exc, "code", "job_failed"),
                            "error_message": message,
                            "warnings": [],
                        },
                        error=f"{getattr(exc, 'code', 'job_failed')}: {message}",
                    )
                except Exception:
                    log.warning("document_id=%s error=failed_to_update_document", document_id)
        if job.get("type") == "document_embed":
            document_id = str((payload.get("payload") or {}).get("document_id") or "")
            if document_id and user_id:
                jobs_store.update_document_status(user_id, document_id, "failed")
                try:
                    documents_store.update_metadata(
                        user_id,
                        document_id,
                        {
                            "embed_error_code": getattr(exc, "code", "job_failed"),
                            "embed_error_message": message,
                        },
                    )
                except Exception:
                    log.warning("document_id=%s error=failed_to_update_embed_meta", document_id)
        log.error(
            "job_id=%s status=failed attempt=%s max_attempts=%s error_code=%s",
            job_id,
            attempt,
            max_attempts,
            getattr(exc, "code", "job_failed"),
        )
        return

    meta["error_code"] = ""
    meta["error_message"] = ""
    meta["finished_at"] = _now_iso()
    payload["_meta"] = meta
    jobs_store.update_job(job_id, status="done", payload=payload, error=None)
    if job.get("type") in ("document_ingest", "document_embed"):
        document_id = str((payload.get("payload") or {}).get("document_id") or "")
        if document_id and user_id:
            jobs_store.update_document_status(user_id, document_id, "ready")
    if job.get("type") == "document_ingest":
        document_id = str((payload.get("payload") or {}).get("document_id") or "")
        if document_id and user_id:
            jobs_store.update_document_status(user_id, document_id, "ready")
    log.info("job_id=%s status=done attempt=%s", job_id, attempt)


def _autoprocess_scan() -> int:
    if not AUTOPROCESS_ENABLED:
        return 0

    enqueued = 0
    ingest_candidates = documents_store.list_needing_ingest(limit=AUTOPROCESS_BATCH)
    for doc in ingest_candidates:
        user_id = str(doc.get("user_id") or "")
        document_id = str(doc.get("document_id") or "")
        folder_id = str(doc.get("folder_id") or "")
        if not user_id or not document_id or not folder_id:
            continue
        if jobs_store.has_active_job_for_document(user_id=user_id, document_id=document_id, job_type="document_ingest"):
            continue
        payload = {
            "payload": {"document_id": document_id, "folder_id": folder_id},
            "_meta": {
                "attempt": 0,
                "max_attempts": 3,
                "started_at": None,
                "finished_at": None,
                "error_code": "",
                "error_message": "",
            },
        }
        created = jobs_store.create_job(
            user_id=user_id,
            folder_id=folder_id,
            job_type="document_ingest",
            status="queued",
            payload=payload,
        )
        enqueue_job(created["job_id"])
        enqueued += 1

    embed_candidates = documents_store.list_needing_embed(limit=AUTOPROCESS_BATCH)
    for doc in embed_candidates:
        user_id = str(doc.get("user_id") or "")
        document_id = str(doc.get("document_id") or "")
        folder_id = str(doc.get("folder_id") or "")
        if not user_id or not document_id or not folder_id:
            continue
        if jobs_store.has_active_job_for_document(user_id=user_id, document_id=document_id, job_type="document_embed"):
            continue
        payload = {
            "payload": {"document_id": document_id, "folder_id": folder_id},
            "_meta": {
                "attempt": 0,
                "max_attempts": 3,
                "started_at": None,
                "finished_at": None,
                "error_code": "",
                "error_message": "",
            },
        }
        created = jobs_store.create_job(
            user_id=user_id,
            folder_id=folder_id,
            job_type="document_embed",
            status="queued",
            payload=payload,
        )
        enqueue_job(created["job_id"])
        enqueued += 1

    if enqueued:
        log.info("autoprocess enqueued=%s ingest_candidates=%s embed_candidates=%s", enqueued, len(ingest_candidates), len(embed_candidates))
    return enqueued


def main() -> None:
    configure_logging(LOG_LEVEL)
    log.info(
        "jobs_worker started poll_seconds=%s autoprocess_enabled=%s scan_seconds=%s batch=%s",
        JOBS_WORKER_POLL_SECONDS,
        AUTOPROCESS_ENABLED,
        AUTOPROCESS_SCAN_SECONDS,
        AUTOPROCESS_BATCH,
    )
    last_scan = 0.0
    while True:
        job_id = pop_job(JOBS_WORKER_POLL_SECONDS)
        if not job_id:
            now = time.time()
            if AUTOPROCESS_ENABLED and (now - last_scan) >= max(5, AUTOPROCESS_SCAN_SECONDS):
                try:
                    _autoprocess_scan()
                except Exception as exc:
                    log.warning("autoprocess error=%s", _safe_error_message(str(exc)))
                last_scan = now
            time.sleep(0.1)
            continue
        _process_job(job_id)


if __name__ == "__main__":
    main()
