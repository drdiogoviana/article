import hmac
import json
import logging
import os
import time
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Optional

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from jose import jwt, jwk
from jose.exceptions import ExpiredSignatureError

from app.core.config import (
    QUOTAS_ENABLED,
    QUOTAS_USER_DAILY,
    RATE_LIMIT_ENABLED,
    RATE_LIMIT_USER,
)
from app.core.quota import hit_quota
from app.core.rate_limit import hit

log = logging.getLogger("article_saas.auth")
bearer = HTTPBearer(auto_error=False)

_JWKS_CACHE: Dict[str, Any] = {"fetched_at": 0.0, "jwks": None, "url": ""}


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    v = os.getenv(name)
    if v is None:
        return default
    v = v.strip()
    return v if v else default


def _env_int(name: str, default: int) -> int:
    raw = _env(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _supabase_urls() -> tuple[str, str, Optional[str], str]:
    base = _env("SUPABASE_URL")
    if not base:
        raise RuntimeError("SUPABASE_URL não configurada")
    base = base.rstrip("/")
    jwks_url_env = _env("SUPABASE_JWKS_URL")
    jwks_primary = jwks_url_env or f"{base}/auth/v1/certs"
    jwks_fallback = None if jwks_url_env else f"{base}/auth/v1/.well-known/jwks.json"
    issuer_default = f"{base}/auth/v1"
    return base, jwks_primary, jwks_fallback, issuer_default


def _fetch_jwks(jwks_url: str, ttl_seconds: int = 600) -> dict:
    now = time.time()
    cached = _JWKS_CACHE.get("jwks")
    fetched_at = float(_JWKS_CACHE.get("fetched_at") or 0.0)
    cached_url = str(_JWKS_CACHE.get("url") or "")
    if cached and cached_url == jwks_url and (now - fetched_at) < ttl_seconds:
        return cached

    req = urllib.request.Request(jwks_url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        body = r.read().decode("utf-8", errors="ignore")

    jwks = json.loads(body)
    if not isinstance(jwks, dict) or "keys" not in jwks:
        raise RuntimeError("JWKS inválido")

    _JWKS_CACHE["jwks"] = jwks
    _JWKS_CACHE["fetched_at"] = now
    _JWKS_CACHE["url"] = jwks_url
    return jwks


def _select_jwk(jwks: dict, kid: str) -> dict:
    for k in jwks.get("keys", []):
        if k.get("kid") == kid:
            return k
    raise RuntimeError(f"kid não encontrado no JWKS: {kid}")


def _unverified_header(token: str) -> dict:
    try:
        return jwt.get_unverified_header(token)
    except Exception:
        return {}


def _unverified_claims(token: str) -> dict:
    try:
        return jwt.get_unverified_claims(token)
    except Exception:
        return {}


def _validate_exp_nbf(
    claims: Dict[str, Any],
    leeway: int,
    *,
    alg: str,
    kid: Optional[str],
) -> None:
    now = int(time.time())
    exp = claims.get("exp")
    try:
        exp_int = int(exp)
    except (TypeError, ValueError):
        log.warning("JWT exp ausente ou inválido (alg=%s kid=%s).", alg, kid)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")
    if now > exp_int + leeway:
        log.warning("JWT expirado (alg=%s kid=%s).", alg, kid)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

    nbf = claims.get("nbf")
    if nbf is None:
        return
    try:
        nbf_int = int(nbf)
    except (TypeError, ValueError):
        log.warning("JWT nbf inválido (alg=%s kid=%s).", alg, kid)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")
    if now + leeway < nbf_int:
        log.warning("JWT ainda não válido (alg=%s kid=%s).", alg, kid)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")


def verify_supabase_jwt(token: str) -> Dict[str, Any]:
    aud_expected = _env("SUPABASE_JWT_AUD", "authenticated")
    jwt_secret = _env("SUPABASE_JWT_SECRET")  # necessário apenas se alg=HS*
    jwt_leeway = _env_int("JWT_LEEWAY_SECONDS", 60)
    base, jwks_url, jwks_fallback, issuer_default = _supabase_urls()
    iss_expected = _env("SUPABASE_JWT_ISSUER", issuer_default)

    header = _unverified_header(token)
    alg = (header.get("alg") or "").upper()
    kid = header.get("kid")

    unverified = _unverified_claims(token)
    iss_unverified = unverified.get("iss")

    if not alg:
        log.warning("JWT sem alg no header.")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")
    if alg == "NONE":
        log.warning("JWT alg=none não suportado.")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

    try:
        if iss_unverified and iss_unverified != iss_expected:
            log.warning("JWT issuer inesperado (iss=%s expected=%s)", iss_unverified, iss_expected)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

        # sanity check: token precisa ser do seu projeto
        if iss_expected and not str(iss_expected).startswith(base):
            log.warning("JWT issuer fora do SUPABASE_URL (iss=%s base=%s)", iss_expected, base)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

        # Legacy: HS256/HS512...
        if alg.startswith("HS"):
            if not jwt_secret:
                log.warning("JWT alg=%s (HS*) mas SUPABASE_JWT_SECRET não está setada.", alg)
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

            claims = jwt.decode(
                token,
                jwt_secret,
                algorithms=[alg],
                audience=aud_expected,
                issuer=iss_expected,
                options={
                    "verify_at_hash": False,
                    "verify_exp": False,
                    "verify_nbf": False,
                },
            )
            _validate_exp_nbf(claims, jwt_leeway, alg=alg, kid=kid)
            return claims

        # Signing keys: RS256 / ES256 / EdDSA... via JWKS
        if not kid:
            log.warning("JWT alg=%s mas sem kid no header.", alg)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

        try:
            jwks = _fetch_jwks(jwks_url)
        except Exception as e:
            if jwks_fallback:
                log.warning("Falha ao buscar JWKS primary (%s): %s", jwks_url, str(e))
                jwks = _fetch_jwks(jwks_fallback)
            else:
                raise

        jwk_dict = _select_jwk(jwks, kid)
        key = jwk.construct(jwk_dict, alg)

        claims = jwt.decode(
            token,
            key,
            algorithms=[alg],
            audience=aud_expected,
            issuer=iss_expected,
            options={
                "verify_at_hash": False,
                "verify_exp": False,
                "verify_nbf": False,
            },
        )
        _validate_exp_nbf(claims, jwt_leeway, alg=alg, kid=kid)
        return claims

    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token_expired")
    except HTTPException:
        raise
    except Exception as e:
        log.warning("Falha ao validar JWT (alg=%s kid=%s iss=%s): %s", alg, kid, iss_expected, str(e))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")


@dataclass(frozen=True)
class CurrentUser:
    user_id: str
    claims: Dict[str, Any]


def _set_auth_failure(request: Request, reason: str) -> None:
    request.state.auth_failure = reason


async def _apply_user_rate_limit(request: Request, user_id: str) -> None:
    if not RATE_LIMIT_ENABLED:
        return
    result = await hit("user", user_id, RATE_LIMIT_USER)
    if result.storage_unavailable:
        request.state.rate_limit_storage_unavailable = True
    if not result.allowed:
        request.state.rate_limit_hit = True
        request.state.rate_limited = True
        request.state.rate_limit_scope = "user"
        request.state.rate_limit_identifier = user_id
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="rate_limited")


async def _apply_user_quota(request: Request, user_id: str) -> None:
    if not QUOTAS_ENABLED:
        return
    result = await hit_quota("user", user_id, QUOTAS_USER_DAILY)
    if result.storage_unavailable:
        request.state.quota_storage_unavailable = True
    if not result.allowed:
        request.state.quota_hit = True
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="quota_exceeded")


async def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials = Depends(bearer),
) -> CurrentUser:
    if creds is None or not creds.credentials:
        _set_auth_failure(request, "missing_auth")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

    try:
        claims = verify_supabase_jwt(creds.credentials)
    except HTTPException as exc:
        if exc.detail == "token_expired":
            _set_auth_failure(request, "expired")
        else:
            _set_auth_failure(request, "invalid_token")
        raise

    user_id = claims.get("sub")
    if not user_id:
        log.warning("JWT sem sub claim.")
        _set_auth_failure(request, "invalid_token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

    request.state.user_id = str(user_id)
    await _apply_user_rate_limit(request, str(user_id))
    await _apply_user_quota(request, str(user_id))
    return CurrentUser(user_id=str(user_id), claims=claims)


async def require_auth(
    request: Request,
    creds: HTTPAuthorizationCredentials = Depends(bearer),
) -> Dict[str, Any]:
    if creds is None or not creds.credentials:
        _set_auth_failure(request, "missing_auth")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

    try:
        claims = verify_supabase_jwt(creds.credentials)
    except HTTPException as exc:
        if exc.detail == "token_expired":
            _set_auth_failure(request, "expired")
        else:
            _set_auth_failure(request, "invalid_token")
        raise

    user_id = claims.get("sub")
    if not user_id:
        log.warning("JWT sem sub claim.")
        _set_auth_failure(request, "invalid_token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

    request.state.user_id = str(user_id)
    await _apply_user_rate_limit(request, str(user_id))
    await _apply_user_quota(request, str(user_id))
    return claims


def _extract_auth_token(
    authorization: Optional[str],
    creds: Optional[HTTPAuthorizationCredentials],
) -> Optional[str]:
    if creds and creds.credentials:
        token = creds.credentials.strip()
        return token if token else None
    if not authorization:
        return None
    auth = authorization.strip()
    if not auth:
        return None
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
        return token if token else None
    return auth


def require_internal_token(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> None:
    expected = _env("APIARTICLE_AUTH_TOKEN", "")
    if not expected:
        log.warning("APIARTICLE_AUTH_TOKEN nao configurado para rota interna.")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")

    provided = _extract_auth_token(authorization, creds)
    if not provided:
        _set_auth_failure(request, "missing_auth")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")
    if not hmac.compare_digest(provided, expected):
        _set_auth_failure(request, "invalid_api_token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")
