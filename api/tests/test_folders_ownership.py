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


def test_folder_ownership(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_AUD", "authenticated")
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", "https://test.supabase.co/auth/v1")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test-secret")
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
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert response.status_code == 201
    assert response.headers.get("X-Request-ID")
    folder_id = response.json()["id"]

    response = client.get(
        "/v1/folders",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["id"] == folder_id

    response = client.get(
        "/v1/folders",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert response.status_code == 200
    assert response.json()["items"] == []

    response = client.get(
        f"/v1/folders/{folder_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert response.status_code == 200

    response = client.get(
        f"/v1/folders/{folder_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert response.status_code == 404
