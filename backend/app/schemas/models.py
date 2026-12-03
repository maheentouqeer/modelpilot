from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ApplicationBase(BaseModel):
    name: str
    description: Optional[str] = None
    application_type: str = "website_builder"
    baseline_model_id: Optional[str] = None
    active_model_id: Optional[str] = None
    monthly_budget: float = 300.0
    monthly_request_volume: int = 10000
    minimum_quality_score: float = 90.0
    maximum_quality_regression: float = 3.0
    currency: str = "USD"

class ApplicationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    monthly_budget: Optional[float] = None
    monthly_request_volume: Optional[int] = None
    minimum_quality_score: Optional[float] = None
    maximum_quality_regression: Optional[float] = None
    baseline_model_id: Optional[str] = None

class ApplicationResponse(ApplicationBase):
    id: str
    baseline_model_name: Optional[str] = None
    active_model_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class ModelRecord(BaseModel):
    id: str
    provider: str
    provider_model_id: str
    display_name: str
    context_length: Optional[int] = None
    input_price_per_million: Optional[float] = None
    output_price_per_million: Optional[float] = None
    currency: str = "USD"
    status: str = "active"
    metadata_source: str = "openrouter"
    source_url: Optional[str] = None
    first_seen_at: datetime
    last_checked_at: datetime

class PriceSnapshot(BaseModel):
    id: str
    model_id: str
    input_price_per_million: Optional[float] = None
    output_price_per_million: Optional[float] = None
    currency: str = "USD"
    source_url: Optional[str] = None
    checked_at: datetime

class TestPrompt(BaseModel):
    id: str
    application_id: str
    title: str
    category: str
    prompt_text: str
    expected_outcome: Optional[str] = None
    evaluation_criteria: Optional[str] = None
    weight: float = 1.0
    enabled: bool = True

class EvaluationRequest(BaseModel):
    candidate_model_ids: List[str] = Field(..., max_length=2)
    run_mode: str = "quick" # "quick" (3 prompts) or "full" (all enabled prompts)
    prompt_ids: Optional[List[str]] = None

class EvaluationRunResponse(BaseModel):
    id: str
    application_id: str
    status: str
    baseline_model_id: str
    candidate_model_ids: List[str]
    prompt_count: int
    run_mode: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    failure_reason: Optional[str] = None
    supervisor_summary: Optional[str] = None
    created_at: datetime

class EvaluationResultDetail(BaseModel):
    id: str
    evaluation_run_id: str
    prompt_id: str
    prompt_title: Optional[str] = None
    prompt_category: Optional[str] = None
    model_id: str
    model_name: Optional[str] = None
    response_text: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    measured_cost: Optional[float] = None
    currency: str = "USD"
    latency_ms: Optional[float] = None
    quality_score: Optional[float] = None
    score_breakdown: Dict[str, float] = {}
    judge_reason: Optional[str] = None
    validation_results: Dict[str, Any] = {}
    status: str = "completed"

class MigrationProposalResponse(BaseModel):
    id: str
    application_id: str
    evaluation_run_id: str
    previous_model_id: str
    previous_model_name: Optional[str] = None
    proposed_model_id: str
    proposed_model_name: Optional[str] = None
    baseline_quality: float
    candidate_quality: float
    quality_delta: float
    baseline_test_cost: Optional[float] = None
    candidate_test_cost: Optional[float] = None
    estimated_baseline_monthly_cost: Optional[float] = None
    estimated_candidate_monthly_cost: Optional[float] = None
    estimated_monthly_savings: Optional[float] = None
    currency: str = "USD"
    decision: str
    decision_reason: str
    approval_status: str
    approved_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None
    created_at: datetime

class PlaygroundChatRequest(BaseModel):
    prompt: str
    model_id: Optional[str] = None # Defaults to application active model

class PlaygroundChatResponse(BaseModel):
    application_id: str
    model_id: str
    model_display_name: str
    prompt: str
    response_text: str
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    measured_cost: Optional[float] = None
    latency_ms: float
    is_live: bool

class ActivityLogEntry(BaseModel):
    id: str
    application_id: str
    evaluation_run_id: Optional[str] = None
    event_type: str
    agent_name: str
    message: str
    details_json: Dict[str, Any] = {}
    created_at: datetime
