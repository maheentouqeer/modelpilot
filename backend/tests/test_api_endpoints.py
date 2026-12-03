import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.client import db

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_db():
    db.seed_defaults()

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["service"] == "modelpilot-backend"

def test_api_status():
    res = client.get("/api/status")
    assert res.status_code == 200
    data = res.json()
    assert "backend" in data
    assert "database" in data

def test_get_applications():
    res = client.get("/api/applications")
    assert res.status_code == 200
    apps = res.json()
    assert len(apps) > 0
    assert "PixelForge AI" in apps[0]["name"]

def test_get_models():
    res = client.get("/api/models")
    assert res.status_code == 200
    models = res.json()
    assert len(models) >= 4
    provider_model_ids = [m["provider_model_id"] for m in models]
    assert "openai/gpt-4o" in provider_model_ids
    assert "google/gemini-2.5-flash" in provider_model_ids

def test_get_prompts():
    apps = client.get("/api/applications").json()
    app_id = apps[0]["id"]
    res = client.get(f"/api/applications/{app_id}/prompts")
    assert res.status_code == 200
    prompts = res.json()
    assert len(prompts) == 30

def test_playground_chat():
    apps = client.get("/api/applications").json()
    app_id = apps[0]["id"]
    payload = {"prompt": "Write a hero section for PixelForge AI"}
    res = client.post(f"/api/applications/{app_id}/chat", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "response_text" in data
    assert len(data["response_text"]) > 0
    assert "latency_ms" in data
    assert data["model_id"] is not None

def test_activity_log():
    apps = client.get("/api/applications").json()
    app_id = apps[0]["id"]
    res = client.get(f"/api/applications/{app_id}/activity")
    assert res.status_code == 200
    logs = res.json()
    assert isinstance(logs, list)
