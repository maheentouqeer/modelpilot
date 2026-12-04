import pytest
from app.database.client import db
from app.services.migration_service import MigrationService

@pytest.fixture(autouse=True)
def reset_db():
    db.seed_defaults()

def test_approve_proposal():
    # Fetch initial app from in-memory db
    app = list(db.applications.values())[0]
    initial_model = app["active_model_id"]

    # Create a proposal directly in db dict
    prop_id = "test-prop-1"
    db.migration_proposals[prop_id] = {
        "id": prop_id,
        "application_id": app["id"],
        "evaluation_run_id": "test-run-1",
        "previous_model_id": initial_model,
        "proposed_model_id": "22222222-0002-4000-8000-000000000002",
        "baseline_quality": 92.0,
        "candidate_quality": 93.0,
        "quality_delta": 1.0,
        "estimated_monthly_savings": 140.0,
        "decision": "migrate",
        "decision_reason": "Meets quality and savings",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }

    # Approve
    res = MigrationService.approve_proposal(prop_id)
    assert res["status"] == "success"
    assert res["active_model_id"] == "22222222-0002-4000-8000-000000000002"

    # Verify app active model updated
    updated_app = db.applications[app["id"]]
    assert updated_app["active_model_id"] == "22222222-0002-4000-8000-000000000002"

def test_reject_proposal():
    app = list(db.applications.values())[0]

    prop_id = "test-prop-2"
    db.migration_proposals[prop_id] = {
        "id": prop_id,
        "application_id": app["id"],
        "evaluation_run_id": "test-run-2",
        "previous_model_id": app["active_model_id"],
        "proposed_model_id": "22222222-0004-4000-8000-000000000004",
        "baseline_quality": 92.0,
        "candidate_quality": 89.0,
        "quality_delta": -3.0,
        "estimated_monthly_savings": 50.0,
        "decision": "stay_on_baseline",
        "decision_reason": "Below threshold",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }

    res = MigrationService.reject_proposal(prop_id)
    assert res["status"] == "success"

    # Verify app active model remains unchanged
    updated_app = db.applications[app["id"]]
    assert updated_app["active_model_id"] == app["active_model_id"]

def test_rollback_to_baseline():
    app = list(db.applications.values())[0]
    baseline_id = app["baseline_model_id"]

    # Migrate to a new candidate model first
    prop_id = "test-prop-3"
    db.migration_proposals[prop_id] = {
        "id": prop_id,
        "application_id": app["id"],
        "evaluation_run_id": "test-run-3",
        "previous_model_id": baseline_id,
        "proposed_model_id": "22222222-0003-4000-8000-000000000003",
        "baseline_quality": 92.0,
        "candidate_quality": 95.0,
        "quality_delta": 3.0,
        "estimated_monthly_savings": 20.0,
        "decision": "migrate",
        "decision_reason": "High quality",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }
    MigrationService.approve_proposal(prop_id)
    assert db.applications[app["id"]]["active_model_id"] == "22222222-0003-4000-8000-000000000003"

    # Now execute rollback
    rollback_res = MigrationService.rollback_application(app["id"])
    assert rollback_res["status"] == "success"
    assert rollback_res["active_model_id"] == baseline_id

    # Check database state
    restored_app = db.applications[app["id"]]
    assert restored_app["active_model_id"] == baseline_id

def test_cannot_approve_rejected_decision_proposal():
    app = list(db.applications.values())[0]
    prop_id = "test-prop-fail-decision"
    db.migration_proposals[prop_id] = {
        "id": prop_id,
        "application_id": app["id"],
        "evaluation_run_id": "test-run-fail",
        "previous_model_id": app["active_model_id"],
        "proposed_model_id": "22222222-0004-4000-8000-000000000004",
        "baseline_quality": 92.0,
        "candidate_quality": 85.0,
        "quality_delta": -7.0,
        "estimated_monthly_savings": -10.0,
        "decision": "stay_on_baseline",
        "decision_reason": "Quality regressed below threshold",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }

    with pytest.raises(ValueError, match="Cannot approve migration: Deterministic policy decision is 'stay_on_baseline'"):
        MigrationService.approve_proposal(prop_id)

def test_cannot_approve_incomplete_or_failed_eval_run():
    app = list(db.applications.values())[0]
    
    # 1. Incomplete / running eval run
    run_id_running = "run-still-running"
    db.evaluation_runs[run_id_running] = {
        "id": run_id_running,
        "application_id": app["id"],
        "status": "running",
        "failure_reason": None
    }
    prop_id_running = "test-prop-running"
    db.migration_proposals[prop_id_running] = {
        "id": prop_id_running,
        "application_id": app["id"],
        "evaluation_run_id": run_id_running,
        "previous_model_id": app["active_model_id"],
        "proposed_model_id": "22222222-0002-4000-8000-000000000002",
        "baseline_quality": 92.0,
        "candidate_quality": 94.0,
        "quality_delta": 2.0,
        "estimated_monthly_savings": 50.0,
        "decision": "migrate",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }

    with pytest.raises(ValueError, match="Associated evaluation run status is 'running'"):
        MigrationService.approve_proposal(prop_id_running)

    # 2. Failed eval run
    run_id_failed = "run-failed"
    db.evaluation_runs[run_id_failed] = {
        "id": run_id_failed,
        "application_id": app["id"],
        "status": "failed",
        "failure_reason": "API rate limit exceeded during prompt replay"
    }
    prop_id_failed = "test-prop-failed"
    db.migration_proposals[prop_id_failed] = {
        "id": prop_id_failed,
        "application_id": app["id"],
        "evaluation_run_id": run_id_failed,
        "previous_model_id": app["active_model_id"],
        "proposed_model_id": "22222222-0002-4000-8000-000000000002",
        "baseline_quality": 92.0,
        "candidate_quality": 94.0,
        "quality_delta": 2.0,
        "estimated_monthly_savings": 50.0,
        "decision": "migrate",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }

    with pytest.raises(ValueError, match="Associated evaluation run status is 'failed'"):
        MigrationService.approve_proposal(prop_id_failed)

def test_cannot_approve_more_expensive_candidate():
    """Verify Claude 3.5 Sonnet case ($6.25/mo more expensive) cannot be approved."""
    app = list(db.applications.values())[0]
    prop_id = "test-prop-claude-expensive"
    db.migration_proposals[prop_id] = {
        "id": prop_id,
        "application_id": app["id"],
        "evaluation_run_id": "test-run-claude",
        "previous_model_id": app["active_model_id"],
        "proposed_model_id": "22222222-0003-4000-8000-000000000003", # Claude 3.5 Sonnet
        "baseline_quality": 93.0,
        "candidate_quality": 95.0,
        "quality_delta": 2.0,
        "estimated_monthly_savings": -6.25,
        "decision": "stay_on_baseline",
        "decision_reason": "Candidate is more expensive by $6.25/mo without sufficient justification.",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }

    with pytest.raises(ValueError, match="Deterministic policy decision is 'stay_on_baseline'"):
        MigrationService.approve_proposal(prop_id)

    # Even if someone forcefully tampered the decision field to 'migrate'
    db.migration_proposals[prop_id]["decision"] = "migrate"
    with pytest.raises(ValueError, match="Candidate is more expensive by \\$6.25/mo"):
        MigrationService.approve_proposal(prop_id)

def test_cannot_approve_excessive_quality_regression():
    """Verify proposal with 5-point quality regression (exceeding 3.0 max threshold) cannot be approved."""
    app = list(db.applications.values())[0]
    app["maximum_quality_regression"] = 3.0
    prop_id = "test-prop-regression-5pts"
    db.migration_proposals[prop_id] = {
        "id": prop_id,
        "application_id": app["id"],
        "evaluation_run_id": "test-run-regression",
        "previous_model_id": app["active_model_id"],
        "proposed_model_id": "22222222-0002-4000-8000-000000000002",
        "baseline_quality": 97.0,
        "candidate_quality": 92.0, # 5.0 points regression, but above 90.0 min quality
        "quality_delta": -5.0,
        "estimated_monthly_savings": 250.0,
        "decision": "stay_on_baseline",
        "decision_reason": "Quality regression of 5.0 points exceeds maximum allowed threshold of 3.0 points.",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }

    with pytest.raises(ValueError, match="Deterministic policy decision is 'stay_on_baseline'"):
        MigrationService.approve_proposal(prop_id)

    # Even if tampered to 'migrate'
    db.migration_proposals[prop_id]["decision"] = "migrate"
    with pytest.raises(ValueError, match="Quality regression of 5.0 points exceeds maximum allowed threshold of 3.0"):
        MigrationService.approve_proposal(prop_id)

def test_cannot_approve_candidate_below_min_quality():
    """Verify candidate below minimum quality bar (< 90.0) cannot be approved."""
    app = list(db.applications.values())[0]
    app["minimum_quality_score"] = 90.0
    prop_id = "test-prop-low-quality"
    db.migration_proposals[prop_id] = {
        "id": prop_id,
        "application_id": app["id"],
        "evaluation_run_id": "test-run-lowq",
        "previous_model_id": app["active_model_id"],
        "proposed_model_id": "22222222-0004-4000-8000-000000000004",
        "baseline_quality": 92.0,
        "candidate_quality": 86.5, # Below 90.0
        "quality_delta": -5.5,
        "estimated_monthly_savings": 100.0,
        "decision": "migrate", # Force check independent enforcement
        "decision_reason": "Low quality",
        "approval_status": "pending",
        "created_at": "2026-12-03T12:00:00Z"
    }

    with pytest.raises(ValueError, match="does not meet configured minimum threshold"):
        MigrationService.approve_proposal(prop_id)

