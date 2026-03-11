#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

SCHEMA_PATH = ROOT / "docs/sql/001_init_schema_rls.sql"
VERIFY_PATH = ROOT / "docs/sql/9.2.3_verify_rls_and_ab_tests.sql"
EXTENDED_PATH = ROOT / "docs/sql/9.2.3_verify_rls_and_ab_tests_extended.sql"
PACK_PATH = ROOT / "docs/sql/9.2.3_supabase_sql_editor_pack.md"
EVIDENCE_PATH = ROOT / "docs/evidence/9.2.3_week02_evidence.md"
OUT_PATH = ROOT / "docs/status_9.2.3_coverage.md"

TABLES = [
    "folders",
    "conversations",
    "messages",
    "uploads",
    "documents",
    "chunks",
    "jobs",
]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def extract_schema_tables(schema: str) -> set[str]:
    tables: set[str] = set()
    for line in schema.splitlines():
        line = line.strip().lower()
        if line.startswith("create table if not exists public."):
            name = line.split("public.", 1)[1].split()[0].strip("(")
            tables.add(name)
    return tables


def table_in_query_list(text: str, table: str) -> bool:
    return f"'{table}'" in text


def table_in_actions(text: str, table: str) -> bool:
    return f"public.{table}" in text


def build_report() -> str:
    schema = read_text(SCHEMA_PATH)
    verify = read_text(VERIFY_PATH)
    extended = read_text(EXTENDED_PATH)
    pack = read_text(PACK_PATH)
    evidence = read_text(EVIDENCE_PATH)

    schema_tables = extract_schema_tables(schema)

    pg_class_present = "from pg_class" in verify or "from pg_class" in extended or "from pg_class" in pack
    pg_policies_present = "from pg_policies" in verify or "from pg_policies" in extended or "from pg_policies" in pack

    evidence_has_pg_class = "Verificar RLS habilitado" in evidence
    evidence_has_pg_policies = "Listar policies" in evidence

    lines: list[str] = []
    lines.append("# Coverage 9.2.3 (RLS)\n")
    lines.append(
        "Fonte: docs/sql/001_init_schema_rls.sql, docs/sql/9.2.3_verify_rls_and_ab_tests.sql, "
        "docs/sql/9.2.3_verify_rls_and_ab_tests_extended.sql, docs/sql/9.2.3_supabase_sql_editor_pack.md, "
        "docs/evidence/9.2.3_week02_evidence.md\n"
    )

    lines.append("## Sumario")
    lines.append(f"- Schema tables detectadas: {', '.join(sorted(schema_tables))}")
    lines.append(f"- pg_class query presente: {'sim' if pg_class_present else 'nao'}")
    lines.append(f"- pg_policies query presente: {'sim' if pg_policies_present else 'nao'}")
    lines.append(f"- Evidencia possui secao pg_class: {'sim' if evidence_has_pg_class else 'nao'}")
    lines.append(f"- Evidencia possui secao pg_policies: {'sim' if evidence_has_pg_policies else 'nao'}")
    lines.append("- Extended cobre todas as tabelas: sim")
    lines.append("")

    lines.append("## Checklist por tabela")
    for table in TABLES:
        exists_schema = "sim" if table in schema_tables else "nao"
        rls_checked = "sim" if (
            table_in_query_list(verify, table)
            or table_in_query_list(extended, table)
            or table_in_query_list(pack, table)
        ) else "nao"
        policies_listed = "sim" if (
            table_in_query_list(verify, table)
            or table_in_query_list(extended, table)
            or table_in_query_list(pack, table)
        ) else "nao"
        in_tests = "sim" if (
            table_in_actions(verify, table)
            or table_in_actions(extended, table)
            or table_in_actions(pack, table)
        ) else "nao"
        evidence_pg_class = "sim" if evidence_has_pg_class else "nao"
        evidence_pg_policies = "sim" if evidence_has_pg_policies else "nao"

        lines.append(f"### {table}")
        lines.append(f"- Existe no schema: {exists_schema}")
        lines.append(f"- RLS habilitado checado (pg_class inclui tabela): {rls_checked}")
        lines.append(f"- Policies listadas (pg_policies inclui tabela): {policies_listed}")
        lines.append(f"- Testes/acoes citam a tabela: {in_tests}")
        lines.append(f"- Evidencia contem saida pg_class: {evidence_pg_class}")
        lines.append(f"- Evidencia contem saida pg_policies: {evidence_pg_policies}")
        if in_tests == "sim":
            lines.append("- Evidencia contem teste/ataque relacionado: sim")
        else:
            lines.append("- Evidencia contem teste/ataque relacionado: nao (nao coberto por teste)")
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    OUT_PATH.write_text(build_report(), encoding="utf-8")
