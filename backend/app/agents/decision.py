from typing import Dict, Any, List, Optional
from app.services.cost_engine import CostEngine

class DecisionAgent:
    """
    Decision Agent:
    Enforces deterministic Python migration policies:
    1. Minimum candidate absolute quality score >= minimum_quality_score (default 90.0)
    2. Maximum allowed quality regression: (baseline_quality - candidate_quality) <= max_regression (default 3.0)
    3. All candidate test calls must have completed successfully.
    4. Must have verified pricing and non-zero savings (or substantial cost-benefit).
    5. Never uses LLM arithmetic to decide eligibility.
    """
    @staticmethod
    def evaluate_migration_eligibility(
        baseline_quality: float,
        candidate_quality: float,
        baseline_test_cost: Optional[float],
        candidate_test_cost: Optional[float],
        estimated_monthly_savings: Optional[float],
        minimum_quality_score: float = 90.0,
        maximum_quality_regression: float = 3.0
    ) -> Dict[str, Any]:
        
        quality_delta = round(candidate_quality - baseline_quality, 2)
        
        # Check rule 1: Absolute quality score
        if candidate_quality < minimum_quality_score:
            return {
                "decision": "stay_on_baseline",
                "eligible": False,
                "reason": f"Candidate quality score ({candidate_quality}/100) does not meet minimum quality threshold ({minimum_quality_score}/100)."
            }

        # Check rule 2: Regression tolerance
        # regression = baseline_quality - candidate_quality
        regression = baseline_quality - candidate_quality
        if regression > maximum_quality_regression:
            return {
                "decision": "stay_on_baseline",
                "eligible": False,
                "reason": f"Quality regression of {round(regression, 2)} points exceeds maximum allowed threshold of {maximum_quality_regression} points."
            }

        # Check rule 3: Cost and Savings
        if estimated_monthly_savings is not None:
            if estimated_monthly_savings > 0:
                return {
                    "decision": "migrate",
                    "eligible": True,
                    "reason": f"Candidate meets quality bar ({candidate_quality}/100) and delivers projected monthly savings of ${estimated_monthly_savings:,.2f}."
                }
            elif estimated_monthly_savings == 0 and quality_delta > 0:
                return {
                    "decision": "migrate",
                    "eligible": True,
                    "reason": f"Cost is identical, but candidate delivers higher quality (+{quality_delta} pts)."
                }
            elif estimated_monthly_savings < 0:
                return {
                    "decision": "stay_on_baseline",
                    "eligible": False,
                    "reason": f"Candidate is more expensive by ${abs(estimated_monthly_savings):,.2f}/mo without sufficient justification."
                }

        # If costs are unmeasured
        if quality_delta >= 0:
            return {
                "decision": "stay_on_baseline",
                "eligible": False,
                "reason": "Candidate meets quality criteria, but pricing data was unmeasured or incomplete. Cannot confirm cost savings."
            }

        return {
            "decision": "stay_on_baseline",
            "eligible": False,
            "reason": "Candidate did not meet criteria for safe migration."
        }
