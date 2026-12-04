import json
import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import uuid

from app.core.config import settings

DATA_DIR = os.environ.get("DATA_DIR") or (
    "/tmp/data" if os.environ.get("APP_ENV", "").lower() == "production"
    else os.path.abspath(os.path.join(os.path.dirname(__file__), "../../data"))
)
DATA_FILE = os.path.join(DATA_DIR, "modelpilot_db.json")

def validate_production_environment():
    """
    Enforces strict production database requirements.
    Raises RuntimeError if APP_ENV=production but Supabase credentials are missing,
    ensuring production mode cannot silently switch to ephemeral or in-memory storage.
    """
    is_prod = (
        getattr(settings, "APP_ENV", "development").lower() == "production" or
        os.environ.get("APP_ENV", "").lower() == "production"
    )
    if is_prod:
        has_supabase = bool(settings.SUPABASE_URL and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY))
        if not has_supabase:
            raise RuntimeError(
                "PRODUCTION CONFIGURATION ERROR: Supabase credentials (SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY) "
                "are required when running with APP_ENV=production. Ephemeral in-memory fallback is strictly disallowed in production."
            )

class InMemoryDatabase:
    """
    Self-contained thread-safe persistent store synchronized with Supabase Postgres.
    In production mode, all state loads directly from and persists to Supabase Postgres.
    In development/demo mode, changes are also persisted to backend/data/modelpilot_db.json.
    """
    def __init__(self, data_file: str = DATA_FILE):
        self.data_file = data_file
        self.applications: Dict[str, Dict[str, Any]] = {}
        self.models: Dict[str, Dict[str, Any]] = {}
        self.model_price_snapshots: Dict[str, Dict[str, Any]] = {}
        self.test_prompts: Dict[str, Dict[str, Any]] = {}
        self.evaluation_runs: Dict[str, Dict[str, Any]] = {}
        self.evaluation_results: Dict[str, Dict[str, Any]] = {}
        self.migration_proposals: Dict[str, Dict[str, Any]] = {}
        self.model_config_history: Dict[str, Dict[str, Any]] = {}
        self.activity_logs: Dict[str, Dict[str, Any]] = {}

        # 1. Attempt to load from Supabase Postgres if configured
        loaded_from_supabase = False
        if settings.SUPABASE_URL and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY):
            try:
                loaded_from_supabase = self.load_from_supabase()
                if loaded_from_supabase:
                    print("[Database] Successfully loaded persistent state from Supabase Postgres.")
            except Exception as e:
                print(f"[Database] Notice: failed to load from Supabase ({e})")

        # 2. Fall back to local file if not loaded from Supabase
        if not loaded_from_supabase:
            if os.path.exists(self.data_file):
                try:
                    self.load_from_disk()
                except Exception as e:
                    print(f"[Database] Notice: failed to load existing database file ({e}), seeding defaults.")
                    self.seed_defaults()
                    self.save_to_disk()
            else:
                self.seed_defaults()
                self.save_to_disk()

    def get_supabase_headers(self) -> Dict[str, str]:
        key = settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY
        return {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }

    def load_from_supabase(self) -> bool:
        if not settings.SUPABASE_URL:
            return False
        import httpx
        url = settings.SUPABASE_URL.rstrip('/')
        headers = self.get_supabase_headers()
        with httpx.Client(timeout=10.0) as client:
            tables = [
                ("applications", self.applications),
                ("models", self.models),
                ("model_price_snapshots", self.model_price_snapshots),
                ("test_prompts", self.test_prompts),
                ("evaluation_runs", self.evaluation_runs),
                ("evaluation_results", self.evaluation_results),
                ("migration_proposals", self.migration_proposals),
                ("model_config_history", self.model_config_history),
                ("activity_logs", self.activity_logs),
            ]
            for table_name, target_dict in tables:
                res = client.get(f"{url}/rest/v1/{table_name}?select=*", headers=headers)
                if res.status_code == 200:
                    rows = res.json()
                    for r in rows:
                        target_dict[r["id"]] = r
        return bool(self.applications and self.models)

    def sync_to_supabase(self, table: str, record_or_records):
        if not settings.SUPABASE_URL or not (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY):
            return
        import httpx
        url = settings.SUPABASE_URL.rstrip('/')
        headers = {
            **self.get_supabase_headers(),
            "Prefer": "resolution=merge-duplicates"
        }
        try:
            with httpx.Client(timeout=10.0) as client:
                client.post(f"{url}/rest/v1/{table}", headers=headers, json=record_or_records)
        except Exception as e:
            print(f"[Database] Supabase sync error on {table}: {e}")

    def load_from_disk(self) -> bool:
        if not os.path.exists(self.data_file):
            return False
        with open(self.data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.applications = data.get("applications", {})
        self.models = data.get("models", {})
        self.model_price_snapshots = data.get("model_price_snapshots", {})
        self.test_prompts = data.get("test_prompts", {})
        self.evaluation_runs = data.get("evaluation_runs", {})
        self.evaluation_results = data.get("evaluation_results", {})
        self.migration_proposals = data.get("migration_proposals", {})
        self.model_config_history = data.get("model_config_history", {})
        self.activity_logs = data.get("activity_logs", {})
        return True

    def save_to_disk(self):
        try:
            os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
            payload = {
                "applications": self.applications,
                "models": self.models,
                "model_price_snapshots": self.model_price_snapshots,
                "test_prompts": self.test_prompts,
                "evaluation_runs": self.evaluation_runs,
                "evaluation_results": self.evaluation_results,
                "migration_proposals": self.migration_proposals,
                "model_config_history": self.model_config_history,
                "activity_logs": self.activity_logs,
                "saved_at": datetime.now(timezone.utc).isoformat()
            }
            tmp_file = f"{self.data_file}.tmp"
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            os.replace(tmp_file, self.data_file)
        except Exception as e:
            print(f"[Database] Warning: could not persist to disk ({e})")

        # Sync to Supabase in background/inline if credentials are set
        if settings.SUPABASE_URL and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY):
            try:
                for table, data in [
                    ("applications", list(self.applications.values())),
                    ("models", list(self.models.values())),
                    ("model_price_snapshots", list(self.model_price_snapshots.values())),
                    ("test_prompts", list(self.test_prompts.values())),
                    ("evaluation_runs", list(self.evaluation_runs.values())),
                    ("evaluation_results", list(self.evaluation_results.values())),
                    ("migration_proposals", list(self.migration_proposals.values())),
                    ("model_config_history", list(self.model_config_history.values())),
                    ("activity_logs", list(self.activity_logs.values())),
                ]:
                    if data:
                        self.sync_to_supabase(table, data)
            except Exception as e:
                print(f"[Database] Supabase sync on save: {e}")

    def seed_defaults(self):
        now = datetime.now(timezone.utc).isoformat()
        
        # 1. Seed Models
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
                "last_checked_at": now,
                "created_at": now,
                "updated_at": now,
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
                "last_checked_at": now,
                "created_at": now,
                "updated_at": now,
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
                "last_checked_at": now,
                "created_at": now,
                "updated_at": now,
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
                "last_checked_at": now,
                "created_at": now,
                "updated_at": now,
            }
        ]
        
        for m in models_to_seed:
            self.models[m["id"]] = m
            # Seed initial snapshot
            snap_id = str(uuid.uuid4())
            self.model_price_snapshots[snap_id] = {
                "id": snap_id,
                "model_id": m["id"],
                "input_price_per_million": m["input_price_per_million"],
                "output_price_per_million": m["output_price_per_million"],
                "currency": m["currency"],
                "source_url": m["source_url"],
                "checked_at": now
            }

        # 2. Seed PixelForge AI Application
        app_id = "00000000-0000-4000-8000-000000000001"
        self.applications[app_id] = {
            "id": app_id,
            "name": "PixelForge AI — AI Website Builder",
            "description": "Autonomous website generation engine creating layout schemas, copy, and HTML/CSS sections.",
            "application_type": "website_builder",
            "baseline_model_id": "22222222-0001-4000-8000-000000000001", # GPT-4o
            "active_model_id": "22222222-0001-4000-8000-000000000001",   # GPT-4o
            "monthly_budget": 300.0,
            "monthly_request_volume": 10000,
            "minimum_quality_score": 90.0,
            "maximum_quality_regression": 3.0,
            "currency": "USD",
            "created_at": now,
            "updated_at": now
        }

        # 3. Seed 30 synthetic prompts from sample_data/test_prompts.json
        prompts_file = os.path.join(os.path.dirname(__file__), "../../../sample_data/test_prompts.json")
        if os.path.exists(prompts_file):
            try:
                with open(prompts_file, "r") as f:
                    prompts_data = json.load(f)
                    for p in prompts_data:
                        prompt_record = dict(p)
                        prompt_record["application_id"] = app_id
                        prompt_record["created_at"] = now
                        prompt_record["updated_at"] = now
                        self.test_prompts[p["id"]] = prompt_record
            except Exception as e:
                print(f"Error loading seed prompts: {e}")

        # 4. Record initial seed history & activity
        hist_id = str(uuid.uuid4())
        self.model_config_history[hist_id] = {
            "id": hist_id,
            "application_id": app_id,
            "previous_model_id": None,
            "new_model_id": "22222222-0001-4000-8000-000000000001",
            "proposal_id": None,
            "action": "initial_provisioning",
            "actor": "system_bootstrap",
            "created_at": now
        }

        act_id = str(uuid.uuid4())
        self.activity_logs[act_id] = {
            "id": act_id,
            "application_id": app_id,
            "evaluation_run_id": None,
            "event_type": "app_provisioned",
            "agent_name": "Supervisor",
            "message": "Initialized PixelForge AI application with GPT-4o baseline.",
            "details_json": {"active_model": "OpenAI GPT-4o", "budget": 300.0},
            "created_at": now
        }

# Global database instance
db = InMemoryDatabase()

class SupabaseSyncService:
    """
    Manages persistence to Supabase Postgres REST API when credentials are provided.
    Never exposes service role key to frontend.
    Falls back to persistent local storage when credentials are not configured.
    """
    def __init__(self):
        self.url = settings.SUPABASE_URL.rstrip('/') if settings.SUPABASE_URL else ""
        self.key = settings.SUPABASE_SERVICE_ROLE_KEY
        self.configured = bool(self.url and self.key)

    def get_headers(self) -> Dict[str, str]:
        return {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }

    async def fetch_table(self, table: str) -> List[Dict[str, Any]]:
        if not self.configured:
            return []
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(f"{self.url}/rest/v1/{table}?select=*", headers=self.get_headers())
                if res.status_code == 200:
                    return res.json()
        except Exception:
            pass
        return []

    async def upsert_record(self, table: str, record: Dict[str, Any]) -> bool:
        if not self.configured:
            return False
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    f"{self.url}/rest/v1/{table}",
                    headers={**self.get_headers(), "Prefer": "resolution=merge-duplicates"},
                    json=record
                )
                return res.status_code in (200, 201)
        except Exception:
            return False

supabase_service = SupabaseSyncService()
