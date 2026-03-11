import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.append(str(Path(__file__).resolve().parents[2] / "api"))

from app.main import app  # noqa: E402


def test_request_id_generated() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID")


def test_request_id_passthrough() -> None:
    client = TestClient(app)

    response = client.get("/health", headers={"X-Request-ID": "mytest"})

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == "mytest"
