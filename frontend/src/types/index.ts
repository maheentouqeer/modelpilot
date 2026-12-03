export interface Application {
  id: string;
  name: string;
  description?: string;
  application_type: string;
  baseline_model_id?: string;
  baseline_model_name?: string;
  active_model_id?: string;
  active_model_name?: string;
  monthly_budget: number;
  monthly_request_volume: number;
  minimum_quality_score: number;
  maximum_quality_regression: number;
  currency: string;
  created_at: string;
  updated_at: string;
}

export interface Model {
  id: string;
  provider: string;
  provider_model_id: string;
  display_name: string;
  context_length?: number;
  input_price_per_million?: number;
  output_price_per_million?: number;
  currency: string;
  status: string;
  metadata_source: string;
  source_url?: string;
  first_seen_at: string;
  last_checked_at: string;
}

export interface TestPrompt {
  id: string;
  application_id: string;
  title: string;
  category: string;
  prompt_text: string;
  expected_outcome?: string;
  evaluation_criteria?: string;
  weight: number;
  enabled: boolean;
}

export interface EvaluationRun {
  id: string;
  application_id: string;
  status: string;
  baseline_model_id: string;
  candidate_model_ids: string[];
  prompt_count: number;
  run_mode: string;
  started_at: string;
  completed_at?: string;
  failure_reason?: string;
  supervisor_summary?: string;
}

export interface EvaluationResultDetail {
  id: string;
  evaluation_run_id: string;
  prompt_id: string;
  prompt_title?: string;
  prompt_category?: string;
  model_id: string;
  model_name?: string;
  response_text?: string;
  input_tokens?: number;
  output_tokens?: number;
  measured_cost?: number;
  currency: string;
  latency_ms?: number;
  quality_score?: number;
  score_breakdown: Record<string, number>;
  judge_reason?: string;
  validation_results: Record<string, any>;
  status: string;
}

export interface MigrationProposal {
  id: string;
  application_id: string;
  evaluation_run_id: string;
  previous_model_id: string;
  previous_model_name?: string;
  proposed_model_id: string;
  proposed_model_name?: string;
  baseline_quality: number;
  candidate_quality: number;
  quality_delta: number;
  baseline_test_cost?: number;
  candidate_test_cost?: number;
  estimated_baseline_monthly_cost?: number;
  estimated_candidate_monthly_cost?: number;
  estimated_monthly_savings?: number;
  currency: string;
  decision: string;
  decision_reason: string;
  approval_status: string;
  approved_at?: string;
  rejected_at?: string;
  created_at: string;
}

export interface ActivityLog {
  id: string;
  application_id: string;
  evaluation_run_id?: string;
  event_type: string;
  agent_name: string;
  message: string;
  details_json: Record<string, any>;
  created_at: string;
}

export interface ChatResponse {
  application_id: string;
  model_id: string;
  model_display_name: string;
  prompt: string;
  response_text: string;
  input_tokens?: number;
  output_tokens?: number;
  measured_cost?: number;
  latency_ms: number;
  is_live: boolean;
}
