import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
from jose import jwt

sys.path.append(str(Path(__file__).resolve().parents[2] / "api"))

from app.main import app  # noqa: E402
from app.repositories import memory  # noqa: E402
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


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _setup_env(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_AUD", "authenticated")
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", "https://test.supabase.co/auth/v1")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test-secret")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("LLM_EMBED_DIM", "16")
    monkeypatch.setattr(auth, "RATE_LIMIT_ENABLED", False)
    monkeypatch.setattr(auth, "QUOTAS_ENABLED", False)
    monkeypatch.setattr(rate_limit_ip, "RATE_LIMIT_ENABLED", False)


def _create_conversation(client: TestClient, token: str) -> str:
    response = client.post(
        "/v1/folders",
        json={"name": "Folder A"},
        headers=_headers(token),
    )
    assert response.status_code == 201
    folder_id = response.json()["id"]

    response = client.post(
        f"/v1/folders/{folder_id}/conversations",
        json={"title": "Chat A"},
        headers=_headers(token),
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_embeddings_endpoint(monkeypatch) -> None:
    _setup_env(monkeypatch)
    memory.reset_storage()
    client = TestClient(app)

    token_a = _make_token(
        "test-secret",
        "https://test.supabase.co/auth/v1",
        "authenticated",
        "user-a",
    )

    response = client.post(
        "/v1/embeddings",
        json={"texts": ["hello", "world"]},
        headers=_headers(token_a),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["dim"] == 16
    assert len(payload["vectors"]) == 2
    assert all(len(vec) == 16 for vec in payload["vectors"])


def test_assistant_creates_message(monkeypatch) -> None:
    _setup_env(monkeypatch)
    memory.reset_storage()
    client = TestClient(app)

    token_a = _make_token(
        "test-secret",
        "https://test.supabase.co/auth/v1",
        "authenticated",
        "user-a",
    )
    conversation_id = _create_conversation(client, token_a)

    response = client.post(
        f"/v1/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "hi"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201

    response = client.post(
        f"/v1/conversations/{conversation_id}/assistant",
        headers=_headers(token_a),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "assistant"
    assert body["content"].startswith("[mock:")

    response = client.get(
        f"/v1/conversations/{conversation_id}/messages",
        headers=_headers(token_a),
    )
    assert response.status_code == 200
    assert len(response.json()["items"]) == 2


def test_assistant_cross_user(monkeypatch) -> None:
    _setup_env(monkeypatch)
    memory.reset_storage()
    client = TestClient(app)

    token_a = _make_token(
        "test-secret",
        "https://test.supabase.co/auth/v1",
        "authenticated",
        "user-a",
    )
    token_b = _make_token(
        "test-secret",
        "https://test.supabase.co/auth/v1",
        "authenticated",
        "user-b",
    )
    conversation_id = _create_conversation(client, token_a)

    response = client.post(
        f"/v1/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "secret"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201

    response = client.post(
        f"/v1/conversations/{conversation_id}/assistant",
        headers=_headers(token_b),
    )
    assert response.status_code == 404
