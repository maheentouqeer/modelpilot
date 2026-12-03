import httpx
import time
from typing import Dict, Any, Optional
from app.core.config import settings

class ProviderClient:
    """
    Client for OpenRouter API: Model catalogue discovery and completions inference.
    Handles timeouts, rate limits, token usage extraction, and latency timing.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.OPENROUTER_API_KEY
        self.base_url = settings.OPENROUTER_BASE_URL

    async def fetch_models(self) -> Dict[str, Any]:
        """Retrieves published model metadata from OpenRouter catalogue."""
        if not self.api_key:
            return {"error": "NO_API_KEY", "message": "OPENROUTER_API_KEY is not configured on the backend."}
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://modelpilot.dev",
            "X-Title": "ModelPilot"
        }
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.get(f"{self.base_url}/models", headers=headers)
                if response.status_code == 200:
                    return response.json()
                return {
                    "error": f"HTTP_{response.status_code}",
                    "message": response.text
                }
            except Exception as e:
                return {"error": "NETWORK_ERROR", "message": str(e)}

    async def generate_completion(
        self,
        provider_model_id: str,
        prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        """
        Calls OpenRouter chat completions.
        Measures exact round-trip latency and captures reported input/output token usage.
        """
        if not self.api_key:
            return {"error": "NO_API_KEY", "message": "OPENROUTER_API_KEY not configured"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://modelpilot.dev",
            "X-Title": "ModelPilot Evaluation Lab"
        }

        payload = {
            "model": provider_model_id,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        start_time = time.perf_counter()
        async with httpx.AsyncClient(timeout=45.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload
                )
                latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
                
                if response.status_code == 200:
                    data = response.json()
                    choices = data.get("choices", [])
                    content = choices[0]["message"]["content"] if choices else ""
                    usage = data.get("usage", {})
                    input_tokens = usage.get("prompt_tokens")
                    output_tokens = usage.get("completion_tokens")

                    return {
                        "status": "success",
                        "response_text": content,
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "latency_ms": latency_ms,
                        "raw_model_id": data.get("model", provider_model_id)
                    }
                else:
                    return {
                        "status": "error",
                        "error_code": f"HTTP_{response.status_code}",
                        "message": response.text,
                        "latency_ms": latency_ms
                    }
            except Exception as e:
                latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
                return {
                    "status": "error",
                    "error_code": "NETWORK_EXCEPTION",
                    "message": str(e),
                    "latency_ms": latency_ms
                }
