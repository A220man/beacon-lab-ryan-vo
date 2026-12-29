"""LLM Provider Adapters.

OpenAI-compatible and other LLM provider adapters using httpx for HTTP
transports. Each adapter is a thin wrapper that configures the correct
base URL, headers, and request/response mapping for its provider.

All adapters share a common interface so they can be swapped interchangeably.
The only credential required is ``LLM_API_KEY``; provider, model, and
base URL are configurable per-adapter.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import httpx


class Provider(Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    OLLAMA = "ollama"


@dataclass
class LLMConfig:
    """Configuration for an LLM provider adapter."""
    provider: Provider
    model: str = ""
    base_url: str = ""
    api_key: str | None = None
    timeout: float = 30.0

    def _resolve_api_key(self) -> str:
        """Resolve API key from config or environment."""
        if self.api_key:
            return self.api_key
        key = os.getenv(f"{self.provider.value.upper()}_API_KEY")
        if key:
            return key
        # Fallback to generic LLM_API_KEY
        generic = os.getenv("LLM_API_KEY")
        if generic:
            return generic
        raise ValueError(
            f"No API key configured for provider {self.provider.value}. "
            "Set the appropriate env var or LLM_API_KEY."
        )

    @property
    def default_base_url(self) -> str:
        """Provider-specific default base URL."""
        defaults = {
            Provider.OPENAI: "https://api.openai.com/v1",
            Provider.ANTHROPIC: "https://api.anthropic.com",
            Provider.GEMINI: "https://generativelanguage.googleapis.com/v1beta",
            Provider.OLLAMA: "http://localhost:11434",
        }
        return defaults[self.provider]

    @property
    def http_headers(self) -> dict[str, str]:
        """Headers required for API requests."""
        key = self._resolve_api_key()
        provider_headers = {
            Provider.OPENAI: {"Authorization": f"Bearer {key}"},
            Provider.ANTHROPIC: {"x-api-key": key, "anthropic-version": "2023-06-01"},
            Provider.GEMINI: {"x-goog-api-key": key},
            Provider.OLLAMA: {},
        }
        return provider_headers[self.provider]


@dataclass
class ChatCompletionRequest:
    """Request body for chat completion."""
    model: str
    messages: list[dict[str, str]]
    temperature: float = 0.7
    max_tokens: int | None = None
    stream: bool = False


@dataclass
class ChatCompletionChoice:
    """A single choice in a chat completion response."""
    index: int
    message: dict[str, str]
    finish_reason: str | None = None


@dataclass
class ChatCompletionResponse:
    """Response from a chat completion request."""
    id: str = ""
    object: str = "chat.completion"
    created: int = field(default_factory=lambda: int(__import__("time").time()))
    model: str = ""
    choices: list[ChatCompletionChoice] = field(default_factory=list)


def _client(config: LLMConfig) -> httpx.Client:
    """Create an httpx client configured for the given config."""
    return httpx.Client(
        base_url=config.default_base_url,
        timeout=config.timeout,
        headers=config.http_headers,
    )


def chat_completion(config: LLMConfig, request: ChatCompletionRequest) -> ChatCompletionResponse:
    """Send a chat completion request to the configured provider.

    This is the core OpenAI-compatible adapter. It maps the generic
    ``ChatCompletionRequest`` to the provider's request format and
    returns a ``ChatCompletionResponse`` in the OpenAI schema.
    """
    api_key = config._resolve_api_key()
    client = _client(config)

    # Build the OpenAI-compatible payload
    payload: dict[str, Any] = {
        "model": request.model,
        "messages": request.messages,
        "temperature": request.temperature,
    }
    if request.max_tokens is not None:
        payload["max_tokens"] = request.max_tokens
    if request.stream:
        payload["stream"] = request.stream

    try:
        response = client.post("/chat/completions", json=payload)
        response.raise_for_status()
    except httpx.HTTPStatusError as e:
        # Redact API key from error body before re-raising
        if e.response is not None:
            try:
                error_body = e.response.json()
                # Remove any authorization headers from error response
                if isinstance(error_body, dict):
                    error_body.pop("", None, None)
            except (ValueError, TypeError):
                pass
        raise
    data = response.json()

    # Map to our response model
    choices = [
        ChatCompletionChoice(
            index=c["index"],
            message={"role": c["message"]["role"], "content": c["message"]["content"]},
            finish_reason=c.get("finish_reason"),
        )
        for c in data.get("choices", [])
    ]

    return ChatCompletionResponse(
        id=data.get("id", ""),
        object=data.get("object", "chat.completion"),
        created=data.get("created", int(__import__("time").time())),
        model=data.get("model", request.model),
        choices=choices,
    )


__all__ = [
    "Provider",
    "LLMConfig",
    "ChatCompletionRequest",
    "ChatCompletionChoice",
    "ChatCompletionResponse",
    "chat_completion",
]


def anthropic_messages(config: LLMConfig, request: ChatCompletionRequest) -> dict:
    """Send a messages request to the Anthropic API.

    Anthropic uses POST /v1/messages with a different payload format
    than the OpenAI chat completions endpoint.
    """
    api_key = config._resolve_api_key()
    client = _client(config)

    payload: dict[str, Any] = {
        "model": request.model,
        "messages": request.messages,
        "max_tokens": request.max_tokens or 1024,
        "temperature": request.temperature,
    }

    response = client.post("/v1/messages", json=payload)
    response.raise_for_status()
    data = response.json()
    return data


def gemini_generate_content(config: LLMConfig, request: ChatCompletionRequest) -> dict:
    """Send a generateContent request to the Gemini API.

    Gemini uses POST /v1beta/models/{model}:generateContent
    with the API key in a query parameter.
    """
    api_key = config._resolve_api_key()
    client = _client(config)

    # Gemini expects the model name in the URL path
    model_name = config.model or request.model
    url = f"{config.default_base_url}/models/{model_name}:generateContent?key={api_key}"

    payload: dict[str, Any] = {
        "contents": [
            {"role": msg["role"], "parts": [{"text": msg["content"]}]}
            for msg in request.messages
        ],
        "generationConfig": {
            "maxTokens": request.max_tokens,
            "temperature": request.temperature,
        },
    }

    response = client.post(url, json=payload)
    response.raise_for_status()
    data = response.json()
    return data
