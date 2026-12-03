import json
import re
from typing import Dict, Any

class ResponseValidator:
    @staticmethod
    def validate_json(text: str) -> Dict[str, Any]:
        """Checks if text contains valid JSON."""
        # Try direct load
        cleaned = text.strip()
        # Strip markdown fences if present
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        try:
            parsed = json.loads(cleaned)
            return {"valid_json": True, "parsed_type": type(parsed).__name__}
        except Exception as e:
            return {"valid_json": False, "error": str(e)}

    @staticmethod
    def validate_html_tags(text: str, required_tags: list = None) -> Dict[str, Any]:
        """Checks if text contains basic HTML elements."""
        tags = re.findall(r'<([a-zA-Z0-9]+)(\s|>|/)', text)
        found_tags = set([t[0].lower() for t in tags])
        result = {"has_html": len(found_tags) > 0, "found_tags": list(found_tags)}
        if required_tags:
            missing = [req for req in required_tags if req.lower() not in found_tags]
            result["missing_required_tags"] = missing
            result["meets_tag_requirements"] = len(missing) == 0
        return result

    @staticmethod
    def validate_required_phrases(text: str, phrases: list) -> Dict[str, Any]:
        """Checks if required phrases appear in text (case-insensitive)."""
        lower_text = text.lower()
        matched = [p for p in phrases if p.lower() in lower_text]
        missing = [p for p in phrases if p.lower() not in lower_text]
        return {
            "all_phrases_present": len(missing) == 0,
            "matched_phrases": matched,
            "missing_phrases": missing
        }

    @staticmethod
    def run_prompt_validators(prompt_category: str, prompt_text: str, response_text: str) -> Dict[str, Any]:
        """Runs category-appropriate deterministic Python validators."""
        results = {}
        cat_lower = prompt_category.lower()
        
        if "json" in cat_lower or "structured" in cat_lower:
            results["json_validation"] = ResponseValidator.validate_json(response_text)
            
        if "html" in cat_lower or "component" in cat_lower:
            results["html_validation"] = ResponseValidator.validate_html_tags(response_text)
            
        # Common checks
        results["char_count"] = len(response_text)
        results["word_count"] = len(response_text.split())
        results["non_empty"] = len(response_text.strip()) > 0
        
        return results
