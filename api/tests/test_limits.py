import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
from jose import jwt

sys.path.append(str(Path(__file__).resolve().parents[2] / "api"))

from app.core.quota import QuotaResult  # noqa: E402
from app.core.rate_limit import RateLimitResult  # noqa: E402
from app.main import app  # noqa: E402
import app.core.auth as auth  # noqa: E402
import app.core.middleware.rate_limit_ip as rate_limit_ip  # noqa: E402


def _make_token(secret: str, issuer: str, audience: str, subject: str) -> str:
    now = int(time.time())
    payload = {
        "sub": subject,
        "iss": issuer,
        "aud": audience,
        "iat": now,
        "exp": now + 3600,
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def _base_env(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_AUD", "authenticated")
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", "https://test.supabase.co/auth/v1")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test-secret")


def test_rate_limit_429(monkeypatch) -> None:
    _base_env(monkeypatch)
    token = _make_token("test-secret", "https://test.supabase.co/auth/v1", "authenticated", "user-123")

    async def fake_hit(scope: str, identifier: str, limit: str) -> RateLimitResult:
        return RateLimitResult(
            allowed=False,
            count=101,
            limit=100,
            window_seconds=60,
            retry_after=60,
        )

    monkeypatch.setattr(auth, "hit", fake_hit)
    monkeypatch.setattr(auth, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(auth, "QUOTAS_ENABLED", False)
    monkeypatch.setattr(rate_limit_ip, "RATE_LIMIT_ENABLED", False)

    client = TestClient(app)
    response = client.get("/v1/ping", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 429
    assert response.json()["detail"] == "rate_limited"


def test_quota_429(monkeypatch) -> None:
    _base_env(monkeypatch)
    token = _make_token("test-secret", "https://test.supabase.co/auth/v1", "authenticated", "user-123")

    async def fake_hit_quota(scope: str, identifier: str, limit: str) -> QuotaResult:
        return QuotaResult(
            allowed=False,
            count=1001,
            limit=1000,
            window_seconds=86400,
            reset_seconds=3600,
        )

    monkeypatch.setattr(auth, "hit_quota", fake_hit_quota)
    monkeypatch.setattr(auth, "RATE_LIMIT_ENABLED", False)
    monkeypatch.setattr(auth, "QUOTAS_ENABLED", True)
    monkeypatch.setattr(rate_limit_ip, "RATE_LIMIT_ENABLED", False)

    client = TestClient(app)
    response = client.get("/v1/ping", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 429
    assert response.json()["detail"] == "quota_exceeded"
