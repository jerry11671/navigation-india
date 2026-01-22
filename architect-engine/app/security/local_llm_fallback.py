from __future__ import annotations

import json
from typing import Any, Dict, Optional


class LocalLLMFallback:
    """
    Local LLM Fallback - Avoid Sending Sensitive Data to External APIs
    
    Strategy:
    1. For sensitive operations, use local LLM (no data leaves infrastructure)
    2. For non-sensitive operations, can use external LLM
    3. Always prefer local for trade secrets
    
    Local LLM Options:
    - Ollama (llama2, mistral, codellama)
    - vLLM (self-hosted)
    - LocalAI
    - GPT4All
    
    Benefits:
    - Zero data exfiltration risk
    - No API costs
    - Full control over model
    - No rate limits
    
    Tradeoffs:
    - Requires GPU infrastructure
    - Lower quality than GPT-4
    - Slower inference
    """

    def __init__(self, *, local_llm_url: Optional[str] = None) -> None:
        self.local_llm_url = local_llm_url or "http://localhost:11434"  # Ollama default
        self._available = False
        self._check_availability()

    def _check_availability(self) -> None:
        """
        Check if local LLM is available.
        """
        try:
            import httpx
            import asyncio
            
            async def check():
                async with httpx.AsyncClient(timeout=5.0) as client:
                    response = await client.get(f"{self.local_llm_url}/api/tags")
                    return response.status_code == 200
            
            self._available = asyncio.run(check())
            
            if self._available:
                print(f"✅ Local LLM available at {self.local_llm_url}")
            else:
                print(f"⚠️ Local LLM not available at {self.local_llm_url}")
        
        except Exception as e:
            print(f"⚠️ Local LLM check failed: {e}")
            self._available = False

    def is_available(self) -> bool:
        """
        Check if local LLM is available.
        """
        return self._available

    async def generate_code(
        self,
        *,
        prompt: str,
        model: str = "codellama",
    ) -> Optional[str]:
        """
        Generate code using local LLM.
        
        Safe for sensitive operations - data never leaves infrastructure.
        """
        if not self._available:
            print("⚠️ Local LLM not available. Cannot generate code locally.")
            return None

        try:
            import httpx
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.local_llm_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                    },
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "")
                else:
                    print(f"❌ Local LLM generation failed: {response.status_code}")
                    return None
        
        except Exception as e:
            print(f"❌ Local LLM generation failed: {e}")
            return None

    async def chat(
        self,
        *,
        messages: list[Dict[str, str]],
        model: str = "llama2",
    ) -> Optional[str]:
        """
        Chat using local LLM.
        
        Safe for sensitive conversations - data never leaves infrastructure.
        """
        if not self._available:
            return None

        try:
            import httpx
            
            # Convert messages to prompt
            prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.local_llm_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                    },
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "")
                else:
                    return None
        
        except Exception as e:
            print(f"❌ Local LLM chat failed: {e}")
            return None


def should_use_local_llm(operation_type: str, data: Dict[str, Any]) -> bool:
    """
    Determine if operation should use local LLM instead of external.
    
    Use local LLM for:
    - Code generation (contains business logic)
    - Financial analysis (contains trade secrets)
    - Strategic planning (competitive intelligence)
    - Compliance fixes (regulatory data)
    
    Can use external LLM for:
    - Customer support (no secrets)
    - General queries (no sensitive data)
    - Content generation (marketing)
    """
    from app.security.data_classification import DataClassifier
    
    # Check if data contains trade secrets
    can_send, violations = DataClassifier.can_send_to_external_api(data)
    
    if not can_send:
        # Contains trade secrets - must use local LLM
        return True
    
    # Check operation type
    sensitive_operations = [
        "code_generation",
        "financial_analysis",
        "strategic_planning",
        "compliance_fix",
        "pricing_optimization",
    ]
    
    if operation_type in sensitive_operations:
        return True
    
    # Safe to use external LLM
    return False
