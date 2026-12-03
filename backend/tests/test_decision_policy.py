import pytest
from app.agents.decision import DecisionAgent

def test_decision_eligible_migration():
    result = DecisionAgent.evaluate_migration_eligibility(
        baseline_quality=92.0,
        candidate_quality=91.5,
        baseline_test_cost=0.015,
        candidate_test_cost=0.001,
        estimated_monthly_savings=140.0,
        minimum_quality_score=90.0,
        maximum_quality_regression=3.0
    )
    assert result["eligible"] is True
    assert result["decision"] == "migrate"
    assert "projected monthly savings" in result["reason"]

def test_decision_fails_minimum_quality():
    # Candidate scored 88 (below min 90) -> Must stay on baseline
    result = DecisionAgent.evaluate_migration_eligibility(
        baseline_quality=92.0,
        candidate_quality=88.0,
        baseline_test_cost=0.015,
        candidate_test_cost=0.001,
        estimated_monthly_savings=140.0,
        minimum_quality_score=90.0,
        maximum_quality_regression=3.0
    )
    assert result["eligible"] is False
    assert result["decision"] == "stay_on_baseline"
    assert "does not meet minimum quality threshold" in result["reason"]

def test_decision_fails_regression_tolerance():
    # Baseline 98, Candidate 92 (regression = 6 pts > tolerance of 3 pts)
    result = DecisionAgent.evaluate_migration_eligibility(
        baseline_quality=98.0,
        candidate_quality=92.0,
        baseline_test_cost=0.015,
        candidate_test_cost=0.001,
        estimated_monthly_savings=140.0,
        minimum_quality_score=90.0,
        maximum_quality_regression=3.0
    )
    assert result["eligible"] is False
    assert result["decision"] == "stay_on_baseline"
    assert "Quality regression" in result["reason"]

def test_decision_more_expensive_rejected():
    # Candidate saves negative money (more expensive)
    result = DecisionAgent.evaluate_migration_eligibility(
        baseline_quality=92.0,
        candidate_quality=93.0,
        baseline_test_cost=0.010,
        candidate_test_cost=0.020,
        estimated_monthly_savings=-100.0,
        minimum_quality_score=90.0,
        maximum_quality_regression=3.0
    )
    assert result["eligible"] is False
    assert result["decision"] == "stay_on_baseline"
    assert "more expensive" in result["reason"]

def test_decision_unmeasured_pricing_rejected():
    # Missing pricing must not be assumed zero or allowed without cost confirmation
    result = DecisionAgent.evaluate_migration_eligibility(
        baseline_quality=94.0,
        candidate_quality=95.0,
        baseline_test_cost=None,
        candidate_test_cost=None,
        estimated_monthly_savings=None,
        minimum_quality_score=90.0,
        maximum_quality_regression=3.0
    )
    assert result["eligible"] is False
    assert result["decision"] == "stay_on_baseline"
    assert "pricing data was unmeasured" in result["reason"]
