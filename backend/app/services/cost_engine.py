from typing import Optional, Tuple

class CostEngine:
    @staticmethod
    def calculate_inference_cost(
        input_tokens: Optional[int],
        output_tokens: Optional[int],
        input_price_per_million: Optional[float],
        output_price_per_million: Optional[float]
    ) -> Optional[float]:
        """
        Deterministic inference cost formula:
        Cost = (input_tokens * input_price_per_million + output_tokens * output_price_per_million) / 1,000,000
        Returns None if any token count or price is missing/None (never invent zero cost).
        """
        if (
            input_tokens is None or 
            output_tokens is None or 
            input_price_per_million is None or 
            output_price_per_million is None
        ):
            return None
        
        raw_cost = (
            (input_tokens * input_price_per_million) + 
            (output_tokens * output_price_per_million)
        ) / 1_000_000.0
        return round(raw_cost, 6)

    @staticmethod
    def project_monthly_cost(
        measured_test_cost: Optional[float],
        test_prompt_count: int,
        monthly_request_volume: int
    ) -> Optional[float]:
        """
        Extrapolates measured test prompt workload to user-configured monthly request volume.
        Average Cost Per Request = measured_test_cost / test_prompt_count
        Estimated Monthly Cost = Average Cost Per Request * monthly_request_volume
        """
        if measured_test_cost is None or test_prompt_count <= 0 or monthly_request_volume < 0:
            return None
        
        avg_cost_per_req = measured_test_cost / float(test_prompt_count)
        monthly_cost = avg_cost_per_req * float(monthly_request_volume)
        return round(monthly_cost, 4)

    @staticmethod
    def calculate_savings(
        baseline_cost: Optional[float],
        candidate_cost: Optional[float]
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        Calculates savings = baseline_cost - candidate_cost
        and percentage_savings = (savings / baseline_cost) * 100
        Returns (savings, percentage_savings) or (None, None) if inputs are missing.
        """
        if baseline_cost is None or candidate_cost is None:
            return (None, None)
        
        savings = round(baseline_cost - candidate_cost, 4)
        pct = 0.0
        if baseline_cost > 0:
            pct = round((savings / baseline_cost) * 100.0, 2)
        return (savings, pct)
