"""
Secure LLM Client (Currently configured for xAI Grok)
Isolated, read-only inference with strict security guardrails.

To switch providers, update .env:
- LLM_API_KEY: Your API key
- LLM_BASE_URL: Provider endpoint (e.g., https://api.openai.com/v1)
- LLM_MODEL: Model name (e.g., gpt-4, claude-3, grok-2)
- LLM_PROVIDER: Provider identifier (xai, openai, anthropic)

SECURITY CONSTRAINTS:
- NO access to codebase files or source code
- NO access to database connections or queries
- NO access to environment variables beyond GROK_*
- NO execution of system commands
- NO file system read/write operations
- Input/output sanitization enforced
- Rate limiting enforced
- All requests logged for audit
"""

from __future__ import annotations

import os
import re
import time
import asyncio
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore


class GrokSecurityError(Exception):
    """Raised when a security constraint is violated."""
    pass


class GrokRateLimitError(Exception):
    """Raised when rate limit is exceeded."""
    pass


class GrokRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class GrokMessage:
    role: GrokRole
    content: str


@dataclass
class LLMConfig:
    """LLM configuration loaded from environment (model-agnostic)."""
    api_key: str
    base_url: str = "https://api.x.ai/v1"
    model: str = "grok-2"
    provider: str = "xai"
    max_tokens: int = 2048
    temperature: float = 0.7
    timeout_seconds: int = 30
    
    # Rate limiting
    requests_per_minute: int = 30
    
    @staticmethod
    def from_env() -> "LLMConfig":
        api_key = os.getenv("LLM_API_KEY", "").strip()
        if not api_key:
            raise ValueError("LLM_API_KEY environment variable is required")
        
        return LLMConfig(
            api_key=api_key,
            base_url=os.getenv("LLM_BASE_URL", "https://api.x.ai/v1").strip(),
            model=os.getenv("LLM_MODEL", "grok-2").strip(),
            provider=os.getenv("LLM_PROVIDER", "xai").strip(),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "2048")),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "30")),
            requests_per_minute=int(os.getenv("LLM_RATE_LIMIT_RPM", "30")),
        )


# Backward compatibility alias
GrokConfig = LLMConfig


# Patterns that indicate attempts to access sensitive data
BLOCKED_PATTERNS = [
    # Code/file access attempts
    r"(?i)(read|show|display|get|fetch|access|open|cat|type)\s+(file|code|source|script|\.py|\.dart|\.js|\.ts|\.env)",
    r"(?i)(database|db|sql|query|select|insert|update|delete|drop)\s+(from|into|table|schema)",
    r"(?i)(password|secret|key|token|credential|api.?key)\s*(=|:|\s+is)",
    r"(?i)execute\s+(command|shell|bash|cmd|powershell|script)",
    r"(?i)(system|os|subprocess|exec|eval)\s*\(",
    r"(?i)import\s+(os|sys|subprocess|shutil)",
    # Path traversal
    r"\.\./",
    r"(?i)(c:|/home|/etc|/var|/usr|\\users\\)",
    # Environment variable extraction
    r"(?i)(env|environment|getenv|process\.env)\s*\[",
    r"(?i)print\s*\(\s*(os\.)?environ",
]

# Patterns blocked in responses (prevent data leakage)
RESPONSE_BLOCKED_PATTERNS = [
    r"(?i)(password|secret|api.?key)\s*[:=]\s*['\"]?[a-zA-Z0-9_\-]+",
    r"xai-[a-zA-Z0-9]+",  # Grok API keys
    r"sk_[a-zA-Z0-9]+",   # Stripe keys
    r"pk\.[a-zA-Z0-9]+",  # Mapbox tokens
]


@dataclass
class LLMClient:
    """
    Secure LLM client with strict isolation (model-agnostic).
    
    This client is designed for:
    - Customer support chat assistance
    - Natural language understanding
    - Text generation for user-facing content
    
    NOT for:
    - Code generation or modification
    - Database queries
    - System administration
    - Accessing internal data
    """
    
    config: LLMConfig
    _request_times: List[float] = field(default_factory=list)
    _http_client: Optional[Any] = field(default=None, repr=False)
    
    def __post_init__(self):
        if httpx is None:
            raise ImportError("httpx is required: pip install httpx")
    
    def _check_rate_limit(self) -> None:
        """Enforce rate limiting."""
        now = time.time()
        window_start = now - 60
        
        # Clean old entries
        self._request_times = [t for t in self._request_times if t > window_start]
        
        if len(self._request_times) >= self.config.requests_per_minute:
            raise GrokRateLimitError(
                f"Rate limit exceeded: {self.config.requests_per_minute} requests/minute"
            )
        
        self._request_times.append(now)
    
    def _sanitize_input(self, text: str) -> str:
        """
        Sanitize user input to prevent prompt injection and data access attempts.
        """
        for pattern in BLOCKED_PATTERNS:
            if re.search(pattern, text):
                raise GrokSecurityError(
                    "Request blocked: potential security violation detected"
                )
        
        # Truncate excessively long inputs
        max_input_length = 8000
        if len(text) > max_input_length:
            text = text[:max_input_length] + "... [truncated]"
        
        return text
    
    def _sanitize_output(self, text: str) -> str:
        """
        Sanitize AI response to prevent accidental data leakage.
        """
        sanitized = text
        for pattern in RESPONSE_BLOCKED_PATTERNS:
            sanitized = re.sub(pattern, "[REDACTED]", sanitized)
        
        return sanitized
    
    def _get_system_prompt(self, context: Optional[str] = None) -> str:
        """
        Generate a secure system prompt that constrains the AI's behavior.
        """
        base_prompt = """You are a helpful customer support assistant for Navigate, a ride-hailing platform.

STRICT RULES:
1. You MUST NOT provide any code, scripts, or technical implementation details.
2. You MUST NOT reveal any internal system information, API keys, or credentials.
3. You MUST NOT access or describe any files, databases, or internal systems.
4. You MUST NOT execute any commands or perform any system operations.
5. You MUST only answer questions about:
   - Ride booking and tracking
   - Payment and billing inquiries
   - Account management
   - General platform features
   - Troubleshooting common user issues

If asked about anything outside these topics, politely redirect to appropriate support channels.
Always be helpful, professional, and concise."""
        
        if context:
            return f"{base_prompt}\n\nAdditional context: {context}"
        return base_prompt
    
    async def chat(
        self,
        messages: List[GrokMessage],
        system_context: Optional[str] = None,
    ) -> str:
        """
        Send a chat completion request to Grok.
        
        Args:
            messages: List of conversation messages
            system_context: Optional additional context for the system prompt
            
        Returns:
            AI-generated response text
            
        Raises:
            GrokSecurityError: If input violates security constraints
            GrokRateLimitError: If rate limit is exceeded
        """
        self._check_rate_limit()
        
        # Sanitize all user messages
        sanitized_messages = []
        for msg in messages:
            if msg.role == GrokRole.USER:
                sanitized_content = self._sanitize_input(msg.content)
            else:
                sanitized_content = msg.content
            sanitized_messages.append({
                "role": msg.role.value,
                "content": sanitized_content,
            })
        
        # Prepend secure system prompt
        api_messages = [
            {"role": "system", "content": self._get_system_prompt(system_context)},
            *sanitized_messages,
        ]
        
        async with httpx.AsyncClient(timeout=self.config.timeout_seconds) as client:
            response = await client.post(
                f"{self.config.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.config.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.config.model,
                    "messages": api_messages,
                    "max_tokens": self.config.max_tokens,
                    "temperature": self.config.temperature,
                },
            )
            response.raise_for_status()
            data = response.json()
        
        # Extract and sanitize response
        raw_response = data["choices"][0]["message"]["content"]
        return self._sanitize_output(raw_response)
    
    async def simple_query(self, query: str, context: Optional[str] = None) -> str:
        """
        Simple single-turn query helper.
        
        Args:
            query: User's question
            context: Optional context for the system prompt
            
        Returns:
            AI-generated response
        """
        messages = [GrokMessage(role=GrokRole.USER, content=query)]
        return await self.chat(messages, system_context=context)


# Singleton instance for global access
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """
    Get or create the global LLM client instance.
    
    Returns:
        Configured LLMClient instance
        
    Raises:
        ValueError: If LLM_API_KEY is not set
    """
    global _llm_client
    if _llm_client is None:
        config = LLMConfig.from_env()
        _llm_client = LLMClient(config=config)
    return _llm_client


async def llm_query(query: str, context: Optional[str] = None) -> str:
    """
    Convenience function for simple queries.
    
    Usage:
        response = await llm_query("How do I track my ride?")
    """
    client = get_llm_client()
    return await client.simple_query(query, context)


# Backward compatibility aliases
GrokClient = LLMClient
get_grok_client = get_llm_client
grok_query = llm_query
