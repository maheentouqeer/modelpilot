from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import datetime, timezone

from app.database.client import db
from app.schemas.models import (
    ApplicationResponse, ApplicationUpdate, ModelRecord, PriceSnapshot,
    TestPrompt, EvaluationRequest, EvaluationRunResponse, EvaluationResultDetail,
    MigrationProposalResponse, PlaygroundChatRequest, PlaygroundChatResponse,
    ActivityLogEntry
)
from app.agents.watcher import WatcherAgent
from app.agents.supervisor import SupervisorCoordinator
from app.services.migration_service import MigrationService
from app.services.provider_client import ProviderClient
from app.services.cost_engine import CostEngine
from app.core.config import settings

router = APIRouter()

watcher_agent = WatcherAgent()
supervisor_coordinator = SupervisorCoordinator()
provider_client = ProviderClient()

# ----------------- Applications -----------------

@router.get("/applications", response_model=List[ApplicationResponse])
async def list_applications():
    apps = list(db.applications.values())
    res = []
    for a in apps:
        b_name = db.models.get(a.get("baseline_model_id"), {}).get("display_name")
        a_name = db.models.get(a.get("active_model_id"), {}).get("display_name")
        res.append({**a, "baseline_model_name": b_name, "active_model_name": a_name})
    return res

@router.get("/applications/{application_id}", response_model=ApplicationResponse)
async def get_application(application_id: str):
    a = db.applications.get(application_id)
    if not a:
        raise HTTPException(status_code=404, detail="Application not found")
    b_name = db.models.get(a.get("baseline_model_id"), {}).get("display_name")
    a_name = db.models.get(a.get("active_model_id"), {}).get("display_name")
    return {**a, "baseline_model_name": b_name, "active_model_name": a_name}

@router.patch("/applications/{application_id}", response_model=ApplicationResponse)
async def update_application(application_id: str, update: ApplicationUpdate):
    a = db.applications.get(application_id)
    if not a:
        raise HTTPException(status_code=404, detail="Application not found")
    
    update_data = update.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        a[k] = v
    a["updated_at"] = datetime.now(timezone.utc).isoformat()
    db.save_to_disk()
    
    b_name = db.models.get(a.get("baseline_model_id"), {}).get("display_name")
    a_name = db.models.get(a.get("active_model_id"), {}).get("display_name")
    return {**a, "baseline_model_name": b_name, "active_model_name": a_name}

# ----------------- Models -----------------

@router.get("/models", response_model=List[ModelRecord])
async def list_models():
    return list(db.models.values())

@router.post("/models/refresh")
async def refresh_models(application_id: Optional[str] = None):
    result = await watcher_agent.refresh_catalog(application_id)
    return result

@router.get("/models/{model_id}/history", response_model=List[PriceSnapshot])
async def get_model_price_history(model_id: str):
    snaps = [s for s in db.model_price_snapshots.values() if s.get("model_id") == model_id]
    snaps.sort(key=lambda x: x["checked_at"], reverse=True)
    return snaps

# ----------------- Test Prompts -----------------

@router.get("/applications/{application_id}/prompts", response_model=List[TestPrompt])
async def list_prompts(application_id: str):
    prompts = [p for p in db.test_prompts.values() if p.get("application_id") == application_id]
    return prompts

# ----------------- Evaluations -----------------

@router.post("/applications/{application_id}/evaluations")
async def trigger_evaluation(application_id: str, request: EvaluationRequest):
    # Guardrails: candidate count limit
    if len(request.candidate_model_ids) > settings.MAX_CANDIDATE_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Candidate model cap exceeded: Maximum {settings.MAX_CANDIDATE_MODELS} candidate models allowed per evaluation run."
        )

    # Guardrails: prompt limit
    if request.prompt_ids and len(request.prompt_ids) > settings.MAX_EVAL_PROMPTS:
        raise HTTPException(
            status_code=400,
            detail=f"Evaluation prompt limit exceeded: Maximum {settings.MAX_EVAL_PROMPTS} prompts allowed per evaluation run."
        )

    # Guardrails: hourly evaluation rate limit
    one_hour_ago = datetime.now(timezone.utc).timestamp() - 3600
    recent_runs = [
        r for r in db.evaluation_runs.values()
        if r.get("started_at") and datetime.fromisoformat(r["started_at"]).timestamp() > one_hour_ago
    ]
    if len(recent_runs) >= settings.MAX_LIVE_EVALUATIONS_PER_HOUR:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit reached: Maximum {settings.MAX_LIVE_EVALUATIONS_PER_HOUR} evaluations per hour. Please wait before triggering another run."
        )

    try:
        result = await supervisor_coordinator.execute_evaluation_workflow(
            application_id=application_id,
            candidate_model_ids=request.candidate_model_ids,
            run_mode=request.run_mode,
            prompt_ids=request.prompt_ids
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/evaluations/{run_id}", response_model=EvaluationRunResponse)
async def get_evaluation_run(run_id: str):
    run = db.evaluation_runs.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    return run

@router.get("/evaluations/{run_id}/results", response_model=List[EvaluationResultDetail])
async def get_evaluation_results(run_id: str):
    results = [r for r in db.evaluation_results.values() if r.get("evaluation_run_id") == run_id]
    enriched = []
    for r in results:
        p = db.test_prompts.get(r.get("prompt_id"), {})
        m = db.models.get(r.get("model_id"), {})
        enriched.append({
            **r,
            "prompt_title": p.get("title", "Untitled Prompt"),
            "prompt_category": p.get("category", "General"),
            "model_name": m.get("display_name", r.get("model_id"))
        })
    return enriched

@router.get("/applications/{application_id}/evaluations", response_model=List[EvaluationRunResponse])
async def list_application_evaluations(application_id: str):
    runs = [r for r in db.evaluation_runs.values() if r.get("application_id") == application_id]
    runs.sort(key=lambda x: x["started_at"], reverse=True)
    return runs

# ----------------- Proposals & Migrations -----------------

@router.get("/applications/{application_id}/proposals", response_model=List[MigrationProposalResponse])
async def list_proposals(application_id: str):
    props = [p for p in db.migration_proposals.values() if p.get("application_id") == application_id]
    enriched = []
    for p in props:
        prev_m = db.models.get(p.get("previous_model_id"), {})
        prop_m = db.models.get(p.get("proposed_model_id"), {})
        enriched.append({
            **p,
            "previous_model_name": prev_m.get("display_name", p.get("previous_model_id")),
            "proposed_model_name": prop_m.get("display_name", p.get("proposed_model_id"))
        })
    enriched.sort(key=lambda x: x["created_at"], reverse=True)
    return enriched

@router.post("/proposals/{proposal_id}/approve")
async def approve_proposal(proposal_id: str):
    try:
        res = MigrationService.approve_proposal(proposal_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/proposals/{proposal_id}/reject")
async def reject_proposal(proposal_id: str):
    try:
        res = MigrationService.reject_proposal(proposal_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/applications/{application_id}/rollback")
async def rollback_application(application_id: str):
    try:
        res = MigrationService.rollback_application(application_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ----------------- Activity Log -----------------

@router.get("/applications/{application_id}/activity", response_model=List[ActivityLogEntry])
async def get_activity_log(application_id: str):
    logs = [l for l in db.activity_logs.values() if l.get("application_id") == application_id]
    logs.sort(key=lambda x: x["created_at"], reverse=True)
    return logs

# ----------------- Demo Playground -----------------

@router.post("/applications/{application_id}/chat", response_model=PlaygroundChatResponse)
async def playground_chat(application_id: str, req: PlaygroundChatRequest):
    if not req.prompt or not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt text cannot be empty.")
    if len(req.prompt) > 4000:
        raise HTTPException(status_code=400, detail="Prompt exceeds maximum length of 4000 characters.")

    app = db.applications.get(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    target_model_id = req.model_id or app.get("active_model_id")
    target_model = db.models.get(target_model_id)
    if not target_model:
        raise HTTPException(status_code=404, detail="Active model record not found")

    is_live = bool(settings.OPENROUTER_API_KEY)
    if is_live:
        res = await provider_client.generate_completion(target_model["provider_model_id"], req.prompt)
        if res.get("status") == "success":
            in_tok = res.get("input_tokens")
            out_tok = res.get("output_tokens")
            lat = res.get("latency_ms", 350.0)
            text = res.get("response_text", "")
        else:
            is_live = False
            in_tok = len(req.prompt.split()) * 2
            out_tok = 120
            lat = 420.0
            text = f"[{target_model['display_name']} - Sandbox Response] Processed: '{req.prompt[:60]}...'. PixelForge website builder components generated successfully."
    else:
        in_tok = len(req.prompt.split()) * 2
        out_tok = 120
        lat = 390.0
        text = f"[{target_model['display_name']} - Demo Active Response] Successfully rendered website structure for request: '{req.prompt}'."

    cost = CostEngine.calculate_inference_cost(
        in_tok, out_tok,
        target_model.get("input_price_per_million"),
        target_model.get("output_price_per_million")
    )

    return {
        "application_id": application_id,
        "model_id": target_model_id,
        "model_display_name": target_model["display_name"],
        "prompt": req.prompt,
        "response_text": text,
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "measured_cost": cost,
        "latency_ms": lat,
        "is_live": is_live
    }
