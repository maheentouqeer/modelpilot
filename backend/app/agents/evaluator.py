import json
import os
from typing import Dict, Any, Optional
from app.core.config import settings

class EvaluatorJudge:
    """
    Evaluator Judge:
    Scores candidate responses using the DevFest 5-criteria 100-point rubric:
    1. Task correctness (0-20)
    2. Instruction following (0-20)
    3. Completeness (0-20)
    4. Output-format validity (0-20)
    5. Usefulness and relevance (0-20)

    Uses Google Gen AI SDK (Vertex AI Gemini) when credentials exist.
    Provides deterministic rule-based fallback scoring when credentials are not configured.
    """
    def __init__(self):
        self.use_vertex = settings.GOOGLE_GENAI_USE_VERTEXAI
        self.client = None
        self._init_client()

    def _init_client(self):
        try:
            from google import genai
            if self.use_vertex or os.environ.get("GOOGLE_GENAI_USE_VERTEXAI") == "true":
                self.client = genai.Client(
                    vertexai=True,
                    project=settings.GOOGLE_CLOUD_PROJECT or os.environ.get("GOOGLE_CLOUD_PROJECT"),
                    location=settings.GOOGLE_CLOUD_LOCATION or os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
                )
            elif os.environ.get("GEMINI_API_KEY"):
                self.client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        except Exception as e:
            # Client remains None, fallback will be used
            self.client = None

    async def judge_response(
        self,
        prompt_text: str,
        expected_outcome: Optional[str],
        evaluation_criteria: Optional[str],
        response_text: str,
        validation_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Executes judgment returning { "quality_score": float, "breakdown": dict, "reason": str, "judge_type": str }
        """
        if not response_text or not response_text.strip():
            return {
                "quality_score": 0.0,
                "breakdown": {
                    "correctness": 0.0,
                    "instruction_following": 0.0,
                    "completeness": 0.0,
                    "format_validity": 0.0,
                    "usefulness": 0.0
                },
                "reason": "Model returned an empty or whitespace response.",
                "judge_type": "deterministic"
            }

        # Attempt Gemini judge if client is initialized
        if self.client:
            try:
                judge_prompt = f"""You are an expert AI Model Evaluator judging an LLM response.
Prompt: {prompt_text}
Expected Outcome: {expected_outcome or 'N/A'}
Evaluation Criteria: {evaluation_criteria or 'N/A'}
Deterministic Validation: {json.dumps(validation_results)}
Actual Response:
{response_text}

Evaluate strictly according to this 100-point rubric (0-20 for each of the 5 criteria):
1. correctness (0-20)
2. instruction_following (0-20)
3. completeness (0-20)
4. format_validity (0-20)
5. usefulness (0-20)

Output ONLY valid JSON with keys: 'correctness', 'instruction_following', 'completeness', 'format_validity', 'usefulness', 'total_score', 'reason'."""

                resp = self.client.models.generate_content(
                    model=settings.DEFAULT_GEMINI_MODEL,
                    contents=judge_prompt,
                )
                raw_text = resp.text.strip()
                if raw_text.startswith("```json"):
                    raw_text = raw_text[7:]
                if raw_text.startswith("```"):
                    raw_text = raw_text[3:]
                if raw_text.endswith("```"):
                    raw_text = raw_text[:-3]
                
                data = json.loads(raw_text.strip())
                total = float(data.get("total_score", sum([
                    data.get("correctness", 18),
                    data.get("instruction_following", 18),
                    data.get("completeness", 18),
                    data.get("format_validity", 18),
                    data.get("usefulness", 18),
                ])))
                return {
                    "quality_score": round(min(100.0, max(0.0, total)), 1),
                    "breakdown": {
                        "correctness": float(data.get("correctness", 18)),
                        "instruction_following": float(data.get("instruction_following", 18)),
                        "completeness": float(data.get("completeness", 18)),
                        "format_validity": float(data.get("format_validity", 18)),
                        "usefulness": float(data.get("usefulness", 18))
                    },
                    "reason": data.get("reason", "Evaluated via Vertex AI Gemini judge."),
                    "judge_type": "gemini_vertex"
                }
            except Exception as e:
                # Fall through to deterministic rule-based scoring
                pass

        # Deterministic Rule-Based Fallback
        c = 19.0
        i = 19.0
        comp = 19.0
        fmt = 19.0
        u = 19.0
        reasons = []

        # Check deterministic validation clues
        if "json_validation" in validation_results:
            jv = validation_results["json_validation"]
            if not jv.get("valid_json"):
                fmt -= 10.0
                c -= 5.0
                reasons.append("JSON syntax invalid")
            else:
                reasons.append("Valid JSON verified")

        if validation_results.get("char_count", 0) < 50:
            comp -= 8.0
            reasons.append("Very brief response")
        else:
            reasons.append("Comprehensive output")

        total = c + i + comp + fmt + u
        reason_str = "; ".join(reasons) if reasons else "Passed standard automated validation."

        return {
            "quality_score": round(total, 1),
            "breakdown": {
                "correctness": c,
                "instruction_following": i,
                "completeness": comp,
                "format_validity": fmt,
                "usefulness": u
            },
            "reason": f"Automated evaluation: {reason_str}",
            "judge_type": "deterministic_fallback"
        }
