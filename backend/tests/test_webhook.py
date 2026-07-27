import os
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["CI_WEBHOOK_API_KEY"] = "test-key"
from fastapi.testclient import TestClient
from app.database import Base, engine
from app.config import settings
from app.main import app

Base.metadata.create_all(engine)
settings.ci_webhook_api_key = "test-key"
client = TestClient(app)

def test_webhook_requires_key():
    response = client.post("/api/webhook/ci-failure", json={"test_name":"login", "status":"failed", "error_message":"boom", "source":"CI"})
    assert response.status_code == 401

def test_webhook_creates_defect():
    response = client.post("/api/webhook/ci-failure", headers={"X-API-Key":"test-key"},
        json={"test_name":"login", "status":"failed", "error_message":"boom", "source":"ignored"})
    assert response.status_code == 201
    assert response.json()["source"] == "CI Pipeline"

def test_static_export_route_is_not_shadowed_by_case_id_route():
    response = client.get("/api/test-cases/export?format=csv")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
