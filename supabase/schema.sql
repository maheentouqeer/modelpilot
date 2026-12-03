-- Supabase Schema for ModelPilot
-- Autonomous AI Model Migration & Operations Platform
-- Designed according to Supabase Postgres Best Practices & DevFest Pakistan 2026 specs

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. applications
CREATE TABLE IF NOT EXISTS applications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    application_type VARCHAR(100) NOT NULL DEFAULT 'website_builder',
    baseline_model_id UUID,
    active_model_id UUID,
    monthly_budget NUMERIC(12, 4) NOT NULL DEFAULT 300.0000,
    monthly_request_volume INTEGER NOT NULL DEFAULT 10000,
    minimum_quality_score NUMERIC(5, 2) NOT NULL DEFAULT 90.00,
    maximum_quality_regression NUMERIC(5, 2) NOT NULL DEFAULT 3.00,
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 2. models
CREATE TABLE IF NOT EXISTS models (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    provider VARCHAR(100) NOT NULL,
    provider_model_id VARCHAR(255) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    context_length INTEGER,
    input_price_per_million NUMERIC(12, 4),
    output_price_per_million NUMERIC(12, 4),
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    metadata_source VARCHAR(100) NOT NULL DEFAULT 'openrouter',
    source_url TEXT,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    last_checked_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    CONSTRAINT uq_models_provider_model UNIQUE (provider, provider_model_id)
);

-- Add foreign key constraints for applications model references
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints 
        WHERE constraint_name = 'fk_app_baseline_model'
    ) THEN
        ALTER TABLE applications 
        ADD CONSTRAINT fk_app_baseline_model 
        FOREIGN KEY (baseline_model_id) REFERENCES models(id) ON DELETE SET NULL;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints 
        WHERE constraint_name = 'fk_app_active_model'
    ) THEN
        ALTER TABLE applications 
        ADD CONSTRAINT fk_app_active_model 
        FOREIGN KEY (active_model_id) REFERENCES models(id) ON DELETE SET NULL;
    END IF;
END $$;

-- 3. model_price_snapshots
CREATE TABLE IF NOT EXISTS model_price_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_id UUID NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    input_price_per_million NUMERIC(12, 4),
    output_price_per_million NUMERIC(12, 4),
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    source_url TEXT,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 4. test_prompts
CREATE TABLE IF NOT EXISTS test_prompts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    prompt_text TEXT NOT NULL,
    expected_outcome TEXT,
    evaluation_criteria TEXT,
    weight NUMERIC(4, 2) NOT NULL DEFAULT 1.00,
    enabled BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 5. evaluation_runs
CREATE TABLE IF NOT EXISTS evaluation_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'running',
    baseline_model_id UUID NOT NULL REFERENCES models(id) ON DELETE RESTRICT,
    candidate_model_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    prompt_count INTEGER NOT NULL DEFAULT 0,
    run_mode VARCHAR(50) NOT NULL DEFAULT 'quick',
    started_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    completed_at TIMESTAMPTZ,
    failure_reason TEXT,
    supervisor_summary TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 6. evaluation_results
CREATE TABLE IF NOT EXISTS evaluation_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    evaluation_run_id UUID NOT NULL REFERENCES evaluation_runs(id) ON DELETE CASCADE,
    prompt_id UUID NOT NULL REFERENCES test_prompts(id) ON DELETE CASCADE,
    model_id UUID NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    response_text TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    measured_cost NUMERIC(12, 6),
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    latency_ms NUMERIC(10, 2),
    quality_score NUMERIC(5, 2),
    score_breakdown JSONB NOT NULL DEFAULT '{}'::jsonb,
    judge_reason TEXT,
    validation_results JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'completed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 7. migration_proposals
CREATE TABLE IF NOT EXISTS migration_proposals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    evaluation_run_id UUID NOT NULL REFERENCES evaluation_runs(id) ON DELETE CASCADE,
    previous_model_id UUID NOT NULL REFERENCES models(id) ON DELETE RESTRICT,
    proposed_model_id UUID NOT NULL REFERENCES models(id) ON DELETE RESTRICT,
    baseline_quality NUMERIC(5, 2) NOT NULL,
    candidate_quality NUMERIC(5, 2) NOT NULL,
    quality_delta NUMERIC(5, 2) NOT NULL,
    baseline_test_cost NUMERIC(12, 6),
    candidate_test_cost NUMERIC(12, 6),
    estimated_baseline_monthly_cost NUMERIC(12, 4),
    estimated_candidate_monthly_cost NUMERIC(12, 4),
    estimated_monthly_savings NUMERIC(12, 4),
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    decision VARCHAR(50) NOT NULL,
    decision_reason TEXT NOT NULL,
    approval_status VARCHAR(50) NOT NULL DEFAULT 'pending',
    approved_at TIMESTAMPTZ,
    rejected_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 8. model_config_history
CREATE TABLE IF NOT EXISTS model_config_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    previous_model_id UUID REFERENCES models(id) ON DELETE SET NULL,
    new_model_id UUID NOT NULL REFERENCES models(id) ON DELETE RESTRICT,
    proposal_id UUID REFERENCES migration_proposals(id) ON DELETE SET NULL,
    action VARCHAR(50) NOT NULL,
    actor VARCHAR(100) NOT NULL DEFAULT 'human_admin',
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 9. activity_logs
CREATE TABLE IF NOT EXISTS activity_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    evaluation_run_id UUID REFERENCES evaluation_runs(id) ON DELETE SET NULL,
    event_type VARCHAR(100) NOT NULL,
    agent_name VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_models_provider_status ON models(provider, status);
CREATE INDEX IF NOT EXISTS idx_snapshots_model_checked ON model_price_snapshots(model_id, checked_at DESC);
CREATE INDEX IF NOT EXISTS idx_prompts_app_enabled ON test_prompts(application_id, enabled);
CREATE INDEX IF NOT EXISTS idx_eval_runs_app_started ON evaluation_runs(application_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_eval_results_run_prompt ON evaluation_results(evaluation_run_id, prompt_id);
CREATE INDEX IF NOT EXISTS idx_proposals_app_status ON migration_proposals(application_id, approval_status);
CREATE INDEX IF NOT EXISTS idx_history_app_created ON model_config_history(application_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_activity_app_created ON activity_logs(application_id, created_at DESC);

-- Enable RLS on all tables (Security Best Practice)
ALTER TABLE applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE models ENABLE ROW LEVEL SECURITY;
ALTER TABLE model_price_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE test_prompts ENABLE ROW LEVEL SECURITY;
ALTER TABLE evaluation_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE evaluation_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE migration_proposals ENABLE ROW LEVEL SECURITY;
ALTER TABLE model_config_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE activity_logs ENABLE ROW LEVEL SECURITY;

-- Service role bypasses RLS by default. For public/anon read-only or application demo access:
CREATE POLICY "Public read applications" ON applications FOR SELECT USING (true);
CREATE POLICY "Public read models" ON models FOR SELECT USING (true);
CREATE POLICY "Public read snapshots" ON model_price_snapshots FOR SELECT USING (true);
CREATE POLICY "Public read prompts" ON test_prompts FOR SELECT USING (true);
CREATE POLICY "Public read runs" ON evaluation_runs FOR SELECT USING (true);
CREATE POLICY "Public read results" ON evaluation_results FOR SELECT USING (true);
CREATE POLICY "Public read proposals" ON migration_proposals FOR SELECT USING (true);
CREATE POLICY "Public read history" ON model_config_history FOR SELECT USING (true);
CREATE POLICY "Public read activity" ON activity_logs FOR SELECT USING (true);
