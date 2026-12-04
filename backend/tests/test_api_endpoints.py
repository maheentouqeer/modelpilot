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

def test_production_environment_validation_fails_without_supabase(monkeypatch):
    from app.database.client import validate_production_environment
    from app.core.config import settings

    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "SUPABASE_URL", "")
    monkeypatch.setattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")

    with pytest.raises(RuntimeError) as exc_info:
        validate_production_environment()
    assert "PRODUCTION CONFIGURATION ERROR" in str(exc_info.value)

def test_database_persistence_across_reloads(tmp_path):
    from app.database.client import InMemoryDatabase
    test_db_path = str(tmp_path / "test_modelpilot_db.json")

    # 1. Initialize empty db -> seeds defaults and writes to disk
    db1 = InMemoryDatabase(data_file=test_db_path)
    assert len(db1.applications) > 0
    app_id = list(db1.applications.keys())[0]

    # 2. Mutate state (e.g. change budget)
    db1.applications[app_id]["monthly_budget"] = 999.0
    db1.save_to_disk()

    # 3. Initialize fresh db pointing to same file -> verifies state persisted
    db2 = InMemoryDatabase(data_file=test_db_path)
    assert db2.applications[app_id]["monthly_budget"] == 999.0

def test_evaluation_candidate_limit_guardrail():
    apps = client.get("/api/applications").json()
    app_id = apps[0]["id"]
    payload = {
        "candidate_model_ids": [
            "22222222-0002-4000-8000-000000000002",
            "22222222-0003-4000-8000-000000000003",
            "22222222-0004-4000-8000-000000000004" # 3 candidates > MAX_CANDIDATE_MODELS (2)
        ],
        "run_mode": "quick"
    }
    res = client.post(f"/api/applications/{app_id}/evaluations", json=payload)
    assert res.status_code in (400, 422)
