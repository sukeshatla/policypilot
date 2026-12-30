import pytest
from fastapi.testclient import TestClient

from app.main import create_app

BODY = {"requestId": "r1", "cpt": "72148", "icd10": ["M54.5"], "serviceDescription": "MRI lumbar spine",
        "clinicalNotes": "Low back pain. Physical therapy for 8 weeks. No prior lumbar MRI."}


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app()) as c:
        yield c


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_requires_api_key(client):
    assert client.post("/v1/analyze", json=BODY).status_code == 401
    assert client.post("/v1/analyze", json=BODY, headers={"x-api-key": "wrong"}).status_code == 401


def test_analyze_ok(client):
    r = client.post("/v1/analyze", json=BODY, headers={"x-api-key": "dev-agent-key"})
    assert r.status_code == 200 and r.json()["recommendation"] in {"APPROVE_RECOMMENDED", "INFO_NEEDED"}


def test_rejects_oversized_notes(client):
    r = client.post("/v1/analyze", json={**BODY, "clinicalNotes": "x" * 20001}, headers={"x-api-key": "dev-agent-key"})
    assert r.status_code == 422
