import pytest
from app.services.cost_engine import CostEngine

def test_calculate_inference_cost_standard():
    # 1,000 prompt tokens at $2.50/M + 500 completion tokens at $10.00/M
    # (1000 * 2.50 + 500 * 10.00) / 1,000,000 = (2500 + 5000) / 1,000,000 = 0.0075
    cost = CostEngine.calculate_inference_cost(
        input_tokens=1000,
        output_tokens=500,
        input_price_per_million=2.50,
        output_price_per_million=10.00
    )
    assert cost == 0.0075

def test_calculate_inference_cost_zero_tokens():
    cost = CostEngine.calculate_inference_cost(
        input_tokens=0,
        output_tokens=0,
        input_price_per_million=2.50,
        output_price_per_million=10.00
    )
    assert cost == 0.0

def test_calculate_inference_cost_missing_price():
    # Rule 14 & Cost Engine: Never treat missing prices as zero; return None
    cost = CostEngine.calculate_inference_cost(
        input_tokens=1000,
        output_tokens=500,
        input_price_per_million=None,
        output_price_per_million=10.00
    )
    assert cost is None

def test_project_monthly_cost():
    # Total test cost of $0.075 across 10 prompts = $0.0075 avg per request
    # Monthly volume = 10,000 reqs -> 10,000 * $0.0075 = $75.00
    projected = CostEngine.project_monthly_cost(
        measured_test_cost=0.075,
        test_prompt_count=10,
        monthly_request_volume=10000
    )
    assert projected == 75.0

def test_calculate_savings():
    # Baseline: $100/mo, Candidate: $25/mo -> $75 savings, 75% reduction
    savings_usd, pct = CostEngine.calculate_savings(
        baseline_cost=100.0,
        candidate_cost=25.0
    )
    assert savings_usd == 75.0
    assert pct == 75.0

def test_calculate_savings_negative():
    # Candidate is more expensive: Baseline $50, Candidate $70 -> -$20 savings
    savings_usd, pct = CostEngine.calculate_savings(
        baseline_cost=50.0,
        candidate_cost=70.0
    )
    assert savings_usd == -20.0
    assert pct == -40.0
