"""
Model API client — unified interface for multiple LLM providers.

Supports:
- Xiaomi MiMo (platform.xiaomimimo.com)
- Anthropic Claude (api.anthropic.com)
- OpenAI (api.openai.com)
- OpenRouter (openrouter.ai)
- Any OpenAI-compatible endpoint
"""

from __future__ import annotations

import os
import time
import json
import logging
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)

# Provider endpoint configurations
PROVIDER_ENDPOINTS = {
    "xiaomi": {
        "base_url": "https://platform.xiaomimimo.com/v1",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer ",
        "env_key": "MIMO_API_KEY",
    },
    "anthropic": {
        "base_url": "https://api.anthropic.com/v1",
        "auth_header": "x-api-key",
        "auth_prefix": "",
        "env_key": "ANTHROPIC_API_KEY",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer ",
        "env_key": "OPENAI_API_KEY",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer ",
        "env_key": "OPENROUTER_API_KEY",
    },
}

# Model to provider mapping
MODEL_PROVIDER_MAP = {
    "mimo-v2.5-pro": "xiaomi",
    "mimo-v2.5-flash": "xiaomi",
    "mimo-v2.5-reasoning": "xiaomi",
    "claude-sonnet-4-20250514": "anthropic",
    "claude-3-5-sonnet-20241022": "anthropic",
    "gpt-4o": "openai",
    "gpt-4o-mini": "openai",
}


class ModelClient:
    """Unified client for calling multiple LLM providers.

    Usage:
        client = ModelClient()
        result = await client.chat(
            model="mimo-v2.5-pro",
            messages=[{"role": "user", "content": "Hello"}],
        )
    """

    def __init__(
        self,
        api_keys: Optional[dict[str, str]] = None,
        timeout: float = 120.0,
        max_retries: int = 2,
    ):
        self.timeout = timeout
        self.max_retries = max_retries

        # Load API keys from env or explicit config
        self._api_keys: dict[str, str] = {}
        for provider, config in PROVIDER_ENDPOINTS.items():
            key = (
                (api_keys or {}).get(provider)
                or os.environ.get(config["env_key"])
                or ""
            )
            if key:
                self._api_keys[provider] = key

        self._client = httpx.AsyncClient(timeout=timeout)
        self._request_count: int = 0

    async def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        tools: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Send a chat completion request.

        Auto-detects provider from model name and routes accordingly.
        """
        provider = MODEL_PROVIDER_MAP.get(model)
        if not provider:
            # Default to xiaomi for unknown models (MiMo ecosystem)
            provider = "xiaomi"

        config = PROVIDER_ENDPOINTS[provider]
        api_key = self._api_keys.get(provider)

        if not api_key:
            # Fallback to simulated response for development
            return self._simulate_response(messages, max_tokens)

        # Build request
        headers = {
            config["auth_header"]: f"{config['auth_prefix']}{api_key}",
            "Content-Type": "application/json",
        }

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if tools:
            payload["tools"] = tools

        # Anthropic uses different format
        if provider == "anthropic":
            return await self._call_anthropic(headers, payload)

        # OpenAI-compatible endpoints
        url = f"{config['base_url']}/chat/completions"

        for attempt in range(self.max_retries + 1):
            try:
                self._request_count += 1
                response = await self._client.post(
                    url, headers=headers, json=payload
                )
                response.raise_for_status()
                data = response.json()

                content = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})

                return {
                    "content": content,
                    "input_tokens": usage.get("prompt_tokens", 0),
                    "output_tokens": usage.get("completion_tokens", 0),
                    "total_tokens": usage.get("total_tokens", 0),
                    "model": data.get("model", model),
                    "provider": provider,
                }

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and attempt < self.max_retries:
                    wait = 2 ** attempt
                    logger.warning(f"Rate limited, waiting {wait}s...")
                    time.sleep(wait)
                    continue
                raise
            except Exception as e:
                if attempt < self.max_retries:
                    logger.warning(f"Request failed (attempt {attempt+1}): {e}")
                    continue
                raise

    async def _call_anthropic(
        self, headers: dict[str, str], payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Call Anthropic's native API format."""
        config = PROVIDER_ENDPOINTS["anthropic"]

        # Convert from OpenAI format
        system_msg = ""
        messages = []
        for msg in payload["messages"]:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                messages.append(msg)

        anthropic_payload = {
            "model": payload["model"],
            "messages": messages,
            "max_tokens": payload.get("max_tokens", 4096),
            "temperature": payload.get("temperature", 0.7),
        }
        if system_msg:
            anthropic_payload["system"] = system_msg

        url = f"{config['base_url']}/messages"

        response = await self._client.post(
            url, headers=headers, json=anthropic_payload
        )
        response.raise_for_status()
        data = response.json()

        content = data["content"][0]["text"]
        usage = data.get("usage", {})

        return {
            "content": content,
            "input_tokens": usage.get("input_tokens", 0),
            "output_tokens": usage.get("output_tokens", 0),
            "total_tokens": usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
            "model": data.get("model", payload["model"]),
            "provider": "anthropic",
        }

    def _simulate_response(
        self, messages: list[dict[str, str]], max_tokens: int
    ) -> dict[str, Any]:
        """Simulate a model response for development/testing."""
        last_msg = messages[-1]["content"] if messages else ""

        # Generate a meaningful simulated response
        response = (
            f"[Simulated response for development]\n\n"
            f"Received {len(messages)} messages. "
            f"Last message: {last_msg[:200]}...\n\n"
            f"To use real models, set the appropriate API key:\n"
            f"  MIMO_API_KEY=your_key\n"
            f"  ANTHROPIC_API_KEY=your_key\n"
            f"  OPENAI_API_KEY=your_key"
        )

        input_tokens = sum(len(m["content"]) // 4 for m in messages)
        output_tokens = len(response) // 4

        return {
            "content": response,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "model": "simulated",
            "provider": "simulated",
        }

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

    @property
    def request_count(self) -> int:
        return self._request_count

    def __repr__(self) -> str:
        providers = list(self._api_keys.keys())
        return f"ModelClient(providers={providers}, requests={self._request_count})"
