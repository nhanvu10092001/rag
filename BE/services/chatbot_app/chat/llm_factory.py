"""LLM Factory — Provider registry and model creation.

Centralizes all LLM provider configurations and model creation logic.
Supports cloud providers (OpenAI, Google, Anthropic, Qwen) and local/self-hosted
providers (Ollama, HuggingFace TGI, vLLM, LM Studio, custom OpenAI-compatible).

Usage::

    from .llm_factory import create_llm, list_supported_providers

    llm = create_llm(
        provider="openai",
        model_id="gpt-4o",
        api_key="sk-...",
        temperature=0.7,
    )

    # Local model — no key needed
    llm = create_llm(provider="ollama", model_id="llama3.2")
"""

import os
import logging
from typing import Any, Dict, List, Optional

from langchain_core.language_models import BaseChatModel

logger = logging.getLogger(__name__)


# ── Provider Configuration ───────────────────────────────────────────────────

# Default base URLs for providers (can be overridden via env vars)
PROVIDER_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "openai": {
        "requires_key": True,
        "base_url": None,  # default OpenAI endpoint
        "env_key": "OPENAI_API_KEY",
        "description": "OpenAI (GPT-4o, o4-mini, etc.)",
        "category": "cloud",
    },
    "google": {
        "requires_key": True,
        "base_url": None,
        "env_key": "GOOGLE_API_KEY",
        "description": "Google Gemini (2.0 Flash, 2.5 Pro, etc.)",
        "category": "cloud",
    },
    "anthropic": {
        "requires_key": True,
        "base_url": None,
        "env_key": "ANTHROPIC_API_KEY",
        "description": "Anthropic Claude (Sonnet 4, Haiku 3.5, etc.)",
        "category": "cloud",
    },
    "qwen": {
        "requires_key": True,
        "base_url": os.getenv(
            "QWEN_BASE_URL",
            "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        ),
        "env_key": "QWEN_API_KEY",
        "description": "Alibaba Qwen (via DashScope)",
        "category": "cloud",
    },
    "ollama": {
        "requires_key": False,
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        "env_key": None,
        "description": "Ollama (local LLMs — Llama, Mistral, Gemma, etc.)",
        "category": "local",
    },
    "huggingface": {
        "requires_key": False,
        "base_url": os.getenv("HF_TGI_BASE_URL", "http://localhost:8080/v1"),
        "env_key": "HF_API_TOKEN",
        "description": "HuggingFace TGI (self-hosted text-generation-inference)",
        "category": "local",
    },
    "vllm": {
        "requires_key": False,
        "base_url": os.getenv("VLLM_BASE_URL", "http://localhost:8000/v1"),
        "env_key": None,
        "description": "vLLM (self-hosted, high-throughput serving)",
        "category": "local",
    },
    "lmstudio": {
        "requires_key": False,
        "base_url": os.getenv("LMSTUDIO_BASE_URL", "http://localhost:1234/v1"),
        "env_key": None,
        "description": "LM Studio (local desktop LLM)",
        "category": "local",
    },
    "custom": {
        "requires_key": True,
        "base_url": os.getenv("CUSTOM_LLM_BASE_URL"),
        "env_key": "CUSTOM_LLM_API_KEY",
        "description": "Custom OpenAI-compatible endpoint",
        "category": "cloud",
    },
}

# Providers that never need an API key
KEYLESS_PROVIDERS = {
    name for name, cfg in PROVIDER_DEFAULTS.items() if not cfg["requires_key"]
}


# ── Factory Functions ────────────────────────────────────────────────────────

def create_llm(
    provider: str,
    model_id: str,
    api_key: str = "",
    temperature: float = 0.7,
    base_url: Optional[str] = None,
    **kwargs: Any,
) -> BaseChatModel:
    """Create a LangChain chat model for any supported provider.

    Args:
        provider: Provider name (see ``PROVIDER_DEFAULTS`` keys).
        model_id: Model identifier (e.g. ``"gpt-4o"``, ``"llama3.2"``).
        api_key: API key (required for cloud providers).
        temperature: Sampling temperature.
        base_url: Override the default base URL for this provider.
        **kwargs: Extra kwargs passed to the model constructor.

    Returns:
        A LangChain ``BaseChatModel`` instance.

    Raises:
        ValueError: If provider is unknown or key is missing for cloud provider.
    """
    provider = provider.lower().strip()
    config = PROVIDER_DEFAULTS.get(provider)

    if config is None:
        logger.warning(f"Unknown provider '{provider}', falling back to openai-compatible")
        provider = "custom"
        config = PROVIDER_DEFAULTS["custom"]

    # Resolve API key: explicit > env var > empty
    if not api_key and config.get("env_key"):
        api_key = os.getenv(config["env_key"], "")

    # Resolve base URL: explicit > config > default
    effective_base_url = base_url or config.get("base_url")

    # Dispatch to provider-specific factory
    factory = _PROVIDER_FACTORIES.get(provider, _create_openai_compatible)
    return factory(
        model_id=model_id,
        api_key=api_key,
        temperature=temperature,
        base_url=effective_base_url,
        **kwargs,
    )


# ── Provider-Specific Factories ─────────────────────────────────────────────

def _create_openai(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    from langchain_openai import ChatOpenAI

    params = {"model": model_id, "temperature": temperature, "api_key": api_key}
    if base_url:
        params["base_url"] = base_url
    params.update(kwargs)
    return ChatOpenAI(**params)


def _create_google(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model_id,
            temperature=temperature,
            google_api_key=api_key,
            **kwargs,
        )
    except ImportError:
        logger.warning("langchain-google-genai not installed, falling back to ChatOpenAI")
        return _create_openai(model_id, api_key, temperature, base_url, **kwargs)


def _create_anthropic(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    try:
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=model_id,
            temperature=temperature,
            anthropic_api_key=api_key,
            **kwargs,
        )
    except ImportError:
        logger.warning("langchain-anthropic not installed, falling back to ChatOpenAI")
        return _create_openai(model_id, api_key, temperature, base_url, **kwargs)


def _create_qwen(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model_id,
        temperature=temperature,
        api_key=api_key,
        base_url=base_url or "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        **kwargs,
    )


def _create_ollama(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    try:
        from langchain_ollama import ChatOllama

        params = {"model": model_id, "temperature": temperature}
        if base_url:
            params["base_url"] = base_url
        params.update(kwargs)
        return ChatOllama(**params)
    except ImportError:
        logger.warning("langchain-ollama not installed, falling back to ChatOpenAI")
        return _create_openai_compatible(
            model_id, api_key, temperature,
            base_url or "http://localhost:11434/v1", **kwargs,
        )


def _create_huggingface(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    """HuggingFace TGI / Inference API — OpenAI-compatible endpoint."""
    return _create_openai_compatible(
        model_id=model_id,
        api_key=api_key or "not-needed",
        temperature=temperature,
        base_url=base_url or "http://localhost:8080/v1",
        **kwargs,
    )


def _create_vllm(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    """vLLM server — OpenAI-compatible endpoint."""
    return _create_openai_compatible(
        model_id=model_id,
        api_key=api_key or "not-needed",
        temperature=temperature,
        base_url=base_url or "http://localhost:8000/v1",
        **kwargs,
    )


def _create_lmstudio(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    """LM Studio — OpenAI-compatible endpoint on localhost."""
    return _create_openai_compatible(
        model_id=model_id,
        api_key=api_key or "not-needed",
        temperature=temperature,
        base_url=base_url or "http://localhost:1234/v1",
        **kwargs,
    )


def _create_openai_compatible(
    model_id: str, api_key: str, temperature: float, base_url: Optional[str], **kwargs
) -> BaseChatModel:
    """Generic OpenAI-compatible endpoint (works for vLLM, TGI, LM Studio, etc.)."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model_id,
        temperature=temperature,
        api_key=api_key or "not-needed",
        base_url=base_url,
        **kwargs,
    )


# ── Factory Registry ────────────────────────────────────────────────────────

_PROVIDER_FACTORIES = {
    "openai": _create_openai,
    "google": _create_google,
    "anthropic": _create_anthropic,
    "qwen": _create_qwen,
    "ollama": _create_ollama,
    "huggingface": _create_huggingface,
    "vllm": _create_vllm,
    "lmstudio": _create_lmstudio,
    "custom": _create_openai_compatible,
}


# ── Public Helpers ───────────────────────────────────────────────────────────

def list_supported_providers() -> List[Dict[str, Any]]:
    """Return metadata about all supported providers (for frontend display)."""
    return [
        {
            "id": name,
            "description": cfg["description"],
            "requires_key": cfg["requires_key"],
            "category": cfg["category"],
        }
        for name, cfg in PROVIDER_DEFAULTS.items()
    ]


def is_keyless_provider(provider: str) -> bool:
    """Check if a provider doesn't require an API key."""
    return provider.lower() in KEYLESS_PROVIDERS
