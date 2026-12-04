from typing import Dict, Any, List
from datetime import datetime, timezone
import uuid

from app.core.config import settings
from app.database.client import db
from app.services.provider_client import ProviderClient

class WatcherAgent:
    """
    Watcher Agent:
    - Queries OpenRouter API for active models and published pricing.
    - Captures timestamped price snapshots.
    - Detects price changes, newly observed models, and availability.
    - Records events to the activity log.
    - Clearly marks when credentials are missing or sample data is used.
    """
    def __init__(self, provider_client: ProviderClient = None):
        self.provider_client = provider_client or ProviderClient()

    async def refresh_catalog(self, application_id: str = None) -> Dict[str, Any]:
        result = await self.provider_client.fetch_models()
        now = datetime.now(timezone.utc).isoformat()
        
        if "error" in result:
            # Fallback or missing API key
            return {
                "status": "warning",
                "message": result.get("message", "OpenRouter API key not configured. Displaying existing catalogue."),
                "updated_count": 0,
                "is_live": False
            }

        models_data = result.get("data", [])
        updated_count = 0
        new_count = 0
        price_change_count = 0

        # We curate or scan relevant models from the feed
        for item in models_data[:50]: # Process top relevant models
            m_id = item.get("id")
            name = item.get("name", m_id)
            pricing = item.get("pricing", {})
            
            # OpenRouter prices are per token; convert to per million tokens
            raw_prompt_price = pricing.get("prompt")
            raw_completion_price = pricing.get("completion")
            
            input_price_m = float(raw_prompt_price) * 1_000_000.0 if raw_prompt_price is not None else None
            output_price_m = float(raw_completion_price) * 1_000_000.0 if raw_completion_price is not None else None
            context_len = item.get("context_length")

            # Check existing
            existing_model = None
            for stored in db.models.values():
                if stored["provider_model_id"] == m_id:
                    existing_model = stored
                    break

            if existing_model:
                old_in = existing_model.get("input_price_per_million")
                old_out = existing_model.get("output_price_per_million")
                
                # Check price change
                if old_in != input_price_m or old_out != output_price_m:
                    price_change_count += 1
                    # Save snapshot
                    snap_id = str(uuid.uuid4())
                    db.model_price_snapshots[snap_id] = {
                        "id": snap_id,
                        "model_id": existing_model["id"],
                        "input_price_per_million": input_price_m,
                        "output_price_per_million": output_price_m,
                        "currency": "USD",
                        "source_url": f"https://openrouter.ai/{m_id}",
                        "checked_at": now
                    }

                existing_model["input_price_per_million"] = input_price_m
                existing_model["output_price_per_million"] = output_price_m
                existing_model["last_checked_at"] = now
                updated_count += 1
            else:
                new_id = str(uuid.uuid4())
                new_record = {
                    "id": new_id,
                    "provider": "openrouter",
                    "provider_model_id": m_id,
                    "display_name": name,
                    "context_length": context_len,
                    "input_price_per_million": input_price_m,
                    "output_price_per_million": output_price_m,
                    "currency": "USD",
                    "status": "active",
                    "metadata_source": "openrouter",
                    "source_url": f"https://openrouter.ai/{m_id}",
                    "first_seen_at": now,
                    "last_checked_at": now,
                    "created_at": now,
                    "updated_at": now
                }
                db.models[new_id] = new_record
                new_count += 1
                
                # Initial snapshot
                snap_id = str(uuid.uuid4())
                db.model_price_snapshots[snap_id] = {
                    "id": snap_id,
                    "model_id": new_id,
                    "input_price_per_million": input_price_m,
                    "output_price_per_million": output_price_m,
                    "currency": "USD",
                    "source_url": f"https://openrouter.ai/{m_id}",
                    "checked_at": now
                }

        # Log activity
        if application_id:
            act_id = str(uuid.uuid4())
            db.activity_logs[act_id] = {
                "id": act_id,
                "application_id": application_id,
                "evaluation_run_id": None,
                "event_type": "model_catalog_refreshed",
                "agent_name": "Watcher",
                "message": f"Refreshed model catalogue from OpenRouter. Found {new_count} new models, {price_change_count} price updates.",
                "details_json": {"new_models": new_count, "price_changes": price_change_count, "updated": updated_count},
                "created_at": now
            }

        db.save_to_disk()
        return {
            "status": "success",
            "is_live": True,
            "new_models": new_count,
            "price_changes": price_change_count,
            "total_updated": updated_count
        }
