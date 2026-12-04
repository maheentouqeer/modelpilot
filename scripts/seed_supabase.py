import os
import json
import httpx
from datetime import datetime, timezone
import uuid

from dotenv import dotenv_values

env_path = os.path.join(os.path.dirname(__file__), "../backend/.env")
env_vals = dotenv_values(env_path)

SUPABASE_URL = env_vals.get("SUPABASE_URL", "https://uhrbxsorkcroivfcwwto.supabase.co")
SUPABASE_KEY = env_vals.get("SUPABASE_SERVICE_ROLE_KEY") or env_vals.get("SUPABASE_ANON_KEY", "")

headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "resolution=merge-duplicates"
}

def seed():
    now = datetime.now(timezone.utc).isoformat()
    app_id = "00000000-0000-4000-8000-000000000001"

    # 1. Models
    models_to_seed = [
        {
            "id": "22222222-0001-4000-8000-000000000001",
            "provider": "openrouter/openai",
            "provider_model_id": "openai/gpt-4o",
            "display_name": "OpenAI GPT-4o (Omni)",
            "context_length": 128000,
            "input_price_per_million": 2.50,
            "output_price_per_million": 10.00,
            "currency": "USD",
            "status": "active",
            "metadata_source": "openrouter",
            "source_url": "https://openrouter.ai/openai/gpt-4o",
            "first_seen_at": now,
            "last_checked_at": now
        },
        {
            "id": "22222222-0002-4000-8000-000000000002",
            "provider": "openrouter/google",
            "provider_model_id": "google/gemini-2.5-flash",
            "display_name": "Google Gemini 2.5 Flash",
            "context_length": 1048576,
            "input_price_per_million": 0.15,
            "output_price_per_million": 0.60,
            "currency": "USD",
            "status": "active",
            "metadata_source": "openrouter",
            "source_url": "https://openrouter.ai/google/gemini-2.5-flash",
            "first_seen_at": now,
            "last_checked_at": now
        },
        {
            "id": "22222222-0003-4000-8000-000000000003",
            "provider": "openrouter/anthropic",
            "provider_model_id": "anthropic/claude-3.5-sonnet",
            "display_name": "Anthropic Claude 3.5 Sonnet",
            "context_length": 200000,
            "input_price_per_million": 3.00,
            "output_price_per_million": 15.00,
            "currency": "USD",
            "status": "active",
            "metadata_source": "openrouter",
            "source_url": "https://openrouter.ai/anthropic/claude-3.5-sonnet",
            "first_seen_at": now,
            "last_checked_at": now
        },
        {
            "id": "22222222-0004-4000-8000-000000000004",
            "provider": "openrouter/meta-llama",
            "provider_model_id": "meta-llama/llama-3.3-70b-instruct",
            "display_name": "Meta Llama 3.3 70B Instruct",
            "context_length": 131072,
            "input_price_per_million": 0.40,
            "output_price_per_million": 0.40,
            "currency": "USD",
            "status": "active",
            "metadata_source": "openrouter",
            "source_url": "https://openrouter.ai/meta-llama/llama-3.3-70b-instruct",
            "first_seen_at": now,
            "last_checked_at": now
        }
    ]

    print("Upserting models...")
    res = httpx.post(f"{SUPABASE_URL}/rest/v1/models", headers=headers, json=models_to_seed)
    print(f"Models status: {res.status_code}")

    # 2. Update Application with baseline & active model
    app_record = {
        "id": app_id,
        "name": "PixelForge AI — AI Website Builder",
        "description": "Autonomous website generation engine creating layout schemas, copy, and HTML/CSS sections.",
        "application_type": "website_builder",
        "baseline_model_id": "22222222-0001-4000-8000-000000000001",
        "active_model_id": "22222222-0001-4000-8000-000000000001",
        "monthly_budget": 300.0,
        "monthly_request_volume": 10000,
        "minimum_quality_score": 90.0,
        "maximum_quality_regression": 3.0,
        "currency": "USD"
    }
    print("Upserting application...")
    res = httpx.post(f"{SUPABASE_URL}/rest/v1/applications", headers=headers, json=app_record)
    print(f"App status: {res.status_code}")

    # 3. Model price snapshots
    snapshots = []
    for m in models_to_seed:
        snapshots.append({
            "id": str(uuid.uuid4()),
            "model_id": m["id"],
            "input_price_per_million": m["input_price_per_million"],
            "output_price_per_million": m["output_price_per_million"],
            "currency": m["currency"],
            "source_url": m["source_url"],
            "checked_at": now
        })
    print("Upserting snapshots...")
    res = httpx.post(f"{SUPABASE_URL}/rest/v1/model_price_snapshots", headers=headers, json=snapshots)
    print(f"Snapshots status: {res.status_code}")

    # 4. Test prompts from sample_data/test_prompts.json
    prompts_file = os.path.join(os.path.dirname(__file__), "../sample_data/test_prompts.json")
    if os.path.exists(prompts_file):
        with open(prompts_file, "r") as f:
            raw_prompts = json.load(f)
        prompts = []
        for p in raw_prompts:
            prompts.append({
                "id": p["id"],
                "application_id": app_id,
                "title": p["title"],
                "category": p["category"],
                "prompt_text": p["prompt_text"],
                "expected_outcome": p.get("expected_outcome"),
                "evaluation_criteria": p.get("evaluation_criteria"),
                "weight": p.get("weight", 1.0),
                "enabled": p.get("enabled", True)
            })
        print(f"Upserting {len(prompts)} test prompts...")
        res = httpx.post(f"{SUPABASE_URL}/rest/v1/test_prompts", headers=headers, json=prompts)
        print(f"Prompts status: {res.status_code}")

    # 5. History & Activity log
    hist = [{
        "id": str(uuid.uuid4()),
        "application_id": app_id,
        "previous_model_id": None,
        "new_model_id": "22222222-0001-4000-8000-000000000001",
        "proposal_id": None,
        "action": "initial_provisioning",
        "actor": "system_bootstrap"
    }]
    print("Upserting config history...")
    res = httpx.post(f"{SUPABASE_URL}/rest/v1/model_config_history", headers=headers, json=hist)
    print(f"History status: {res.status_code}")

    act = [{
        "id": str(uuid.uuid4()),
        "application_id": app_id,
        "evaluation_run_id": None,
        "event_type": "app_provisioned",
        "agent_name": "Supervisor",
        "message": "Initialized PixelForge AI application with GPT-4o baseline in Supabase Postgres.",
        "details_json": {"active_model": "OpenAI GPT-4o", "budget": 300.0}
    }]
    print("Upserting activity log...")
    res = httpx.post(f"{SUPABASE_URL}/rest/v1/activity_logs", headers=headers, json=act)
    print(f"Activity status: {res.status_code}")

    print("Supabase seed complete!")

if __name__ == "__main__":
    seed()
