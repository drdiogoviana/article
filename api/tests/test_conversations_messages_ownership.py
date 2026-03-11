import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
from jose import jwt

sys.path.append(str(Path(__file__).resolve().parents[2] / "api"))

from app.main import app  # noqa: E402
from app.repositories import memory  # noqa: E402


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


def test_conversation_message_flow(monkeypatch) -> None:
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
        "/v1/folders",
        json={"name": "Folder A"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201
    folder_id = response.json()["id"]

    response = client.post(
        f"/v1/folders/{folder_id}/conversations",
        json={"title": "Chat A"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201
    conversation_id = response.json()["id"]

    response = client.get(
        f"/v1/folders/{folder_id}/conversations",
        headers=_headers(token_a),
    )
    assert response.status_code == 200
    assert len(response.json()["items"]) == 1

    response = client.get(
        f"/v1/conversations/{conversation_id}",
        headers=_headers(token_a),
    )
    assert response.status_code == 200

    response = client.patch(
        f"/v1/conversations/{conversation_id}",
        json={"title": "Chat A updated"},
        headers=_headers(token_a),
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Chat A updated"

    response = client.post(
        f"/v1/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "hi"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201
    message_id = response.json()["id"]

    response = client.post(
        f"/v1/conversations/{conversation_id}/messages",
        json={"role": "assistant", "content": "hello"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201

    response = client.get(
        f"/v1/conversations/{conversation_id}/messages",
        headers=_headers(token_a),
    )
    assert response.status_code == 200
    contents = [item["content"] for item in response.json()["items"]]
    assert contents == ["hi", "hello"]

    response = client.get(
        f"/v1/messages/{message_id}",
        headers=_headers(token_a),
    )
    assert response.status_code == 200

    response = client.delete(
        f"/v1/messages/{message_id}",
        headers=_headers(token_a),
    )
    assert response.status_code == 204

    response = client.get(
        f"/v1/messages/{message_id}",
        headers=_headers(token_a),
    )
    assert response.status_code == 404


def test_conversation_message_cross_user(monkeypatch) -> None:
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

    response = client.post(
        "/v1/folders",
        json={"name": "Folder A"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201
    folder_id = response.json()["id"]

    response = client.post(
        f"/v1/folders/{folder_id}/conversations",
        json={"title": "Chat A"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201
    conversation_id = response.json()["id"]

    response = client.post(
        f"/v1/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "secret"},
        headers=_headers(token_a),
    )
    assert response.status_code == 201
    message_id = response.json()["id"]

    response = client.get(
        f"/v1/conversations/{conversation_id}",
        headers=_headers(token_b),
    )
    assert response.status_code == 404

    response = client.get(
        f"/v1/messages/{message_id}",
        headers=_headers(token_b),
    )
    assert response.status_code == 404

    response = client.post(
        f"/v1/folders/{folder_id}/conversations",
        json={"title": "Chat B"},
        headers=_headers(token_b),
    )
    assert response.status_code == 404

    response = client.post(
        f"/v1/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "hack"},
        headers=_headers(token_b),
    )
    assert response.status_code == 404

    response = client.get(
        "/v1/conversations",
        params={"folder_id": folder_id},
        headers=_headers(token_b),
    )
    assert response.status_code == 404
