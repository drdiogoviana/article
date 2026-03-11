import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
from jose import jwt

sys.path.append(str(Path(__file__).resolve().parents[2] / "api"))

from app.main import app  # noqa: E402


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


def test_ping_no_header(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_AUD", "authenticated")
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", "https://test.supabase.co/auth/v1")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test-secret")
    client = TestClient(app)

    response = client.get("/v1/ping")

    assert response.status_code == 401


def test_ping_wrong_token(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_AUD", "authenticated")
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", "https://test.supabase.co/auth/v1")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test-secret")
    client = TestClient(app)

    response = client.get("/v1/ping", headers={"Authorization": "Bearer wrong-token"})

    assert response.status_code == 401


def test_ping_correct_token(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_AUD", "authenticated")
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", "https://test.supabase.co/auth/v1")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test-secret")
    token = _make_token("test-secret", "https://test.supabase.co/auth/v1", "authenticated", "user-123")
    client = TestClient(app)

    response = client.get("/v1/ping", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["ping"] == "pong"
    assert body["user_id"] == "user-123"


def test_internal_ping_correct_token(monkeypatch) -> None:
    monkeypatch.setenv("APIARTICLE_AUTH_TOKEN", "internal-secret")
    client = TestClient(app)

    response = client.get("/internal/ping", headers={"Authorization": "Bearer internal-secret"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["ping"] == "pong"


def test_internal_ping_wrong_token(monkeypatch) -> None:
    monkeypatch.setenv("APIARTICLE_AUTH_TOKEN", "internal-secret")
    client = TestClient(app)

    response = client.get("/internal/ping", headers={"Authorization": "Bearer wrong-internal"})

    assert response.status_code == 401
