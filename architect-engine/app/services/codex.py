from __future__ import annotations

from typing import Any, Dict, Optional

import httpx

from app.core.config import AppConfig
from app.security.llm_safety_layer import LLMSafetyLayer
from app.security.data_classification import DataClassifier, should_use_local_llm
from app.security.local_llm_fallback import LocalLLMFallback


class Codex:
    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        self.local_llm = LocalLLMFallback()

    async def generate_candidate_code(
        self, *, suggestion: str, module_path: str
    ) -> Optional[str]:
        """
        Generate code using LLM.
        
        SECURITY: Uses local LLM for sensitive operations to prevent data leaks.
        """
        # Determine if this is sensitive operation
        operation_data = {"suggestion": suggestion, "module_path": module_path}
        use_local = should_use_local_llm("code_generation", operation_data)
        
        if use_local and self.local_llm.is_available():
            print(" Codex: Using local LLM for sensitive code generation")
            return await self._generate_with_local_llm(suggestion, module_path)
        
        # Use external LLM with safety checks
        if not self.config.codex_api_url or not self.config.codex_api_token:
            print(" Codex API not configured. Cannot generate code.")
            return None
        
        # Validate input safety
        is_safe, reason = LLMSafetyLayer.validate_input(suggestion)
        if not is_safe:
            print(f" Codex: Blocked unsafe prompt - {reason}")
            return None
        
        headers = {"Authorization": f"Bearer {self.config.codex_api_token}"}
        payload: Dict[str, Any] = {
            "suggestion": suggestion,
            "module_path": module_path,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.post(self.config.codex_api_url, json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()

                code = data.get("code")
                if not isinstance(code, str) or not code.strip():
                    raise ValueError("Codex response missing 'code'")
                return code
            except Exception as e:
                print(f" Codex: Code generation failed: {e}")
                return None

    async def _generate_with_local_llm(
        self, suggestion: str, module_path: str
    ) -> Optional[str]:
        """
        Generate code using local LLM (no data leaves infrastructure).
        """
        prompt = f"""
Generate code for the following suggestion:

Suggestion: {suggestion}
Module: {module_path}

Generate complete, production-ready code.
"""
        
        return await self.local_llm.generate_code(prompt=prompt, model="codellama")
