"""
Multi-provider LLM bridge for AI inference.
Supports OpenAI, Anthropic, and local model endpoints.
"""

import os
import logging
from typing import Optional
from enum import Enum

import httpx
import anthropic
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


class LLMProvider(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"


class LLMConfig:
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "openai")
        self.openai_key = os.getenv("OPENAI_API_KEY", "")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.openai_base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

        self.anthropic_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-3-haiku-20240307")

        self.ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/api")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3")


_llm_config = LLMConfig()


async def generate_text(
    prompt: str,
    system_prompt: Optional[str] = None,
    max_tokens: int = 500,
    temperature: float = 0.7,
) -> str:
    """
    Generate text using the configured LLM provider.
    Returns the generated text content or an error message.
    """
    provider = _llm_config.provider

    try:
        if provider == LLMProvider.OPENAI.value:
            return await _generate_openai(prompt, system_prompt, max_tokens, temperature)
        elif provider == LLMProvider.ANTHROPIC.value:
            return await _generate_anthropic(prompt, system_prompt, max_tokens, temperature)
        elif provider == LLMProvider.OLLAMA.value:
            return await _generate_ollama(prompt, system_prompt, max_tokens, temperature)
        else:
            return f"[Unsupported provider: {provider}]"
    except Exception as e:
        logger.error(f"LLM generation failed: {e}")
        return f"[Error: {str(e)}]"


async def _generate_openai(
    prompt: str,
    system_prompt: Optional[str],
    max_tokens: int,
    temperature: float,
) -> str:
    """Generate text using OpenAI API."""
    client = AsyncOpenAI(api_key=_llm_config.openai_key, base_url=_llm_config.openai_base)

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = await client.chat.completions.create(
        model=_llm_config.openai_model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return response.choices[0].message.content or ""


async def _generate_anthropic(
    prompt: str,
    system_prompt: Optional[str],
    max_tokens: int,
    temperature: float,
) -> str:
    """Generate text using Anthropic Claude API."""
    client = anthropic.AsyncAnthropic(api_key=_llm_config.anthropic_key)

    response = await client.messages.create(
        model=_llm_config.anthropic_model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system_prompt or "",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text if response.content else ""


async def _generate_ollama(
    prompt: str,
    system_prompt: Optional[str],
    max_tokens: int,
    temperature: float,
) -> str:
    """Generate text using a local Ollama server."""
    base_url = _llm_config.ollama_base
    model = _llm_config.ollama_model

    async with httpx.AsyncClient(timeout=60) as client:
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system_prompt or "",
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        response = await client.post(f"{base_url}/generate", json=payload)
        response.raise_for_status()
        data = response.json()
        return data.get("response", "")


async def generate_suggestions(
    context: str,
    count: int = 3,
    style: str = "helpful",
) -> list[str]:
    """Generate suggestions based on context."""
    prompt = f"Based on the following conversation context, generate {count} {style} suggestions:\n\n{context}\n\nProvide exactly {count} suggestions, one per line."

    result = await generate_text(prompt, max_tokens=300)
    lines = [line.strip() for line in result.split("\n") if line.strip()]
    return lines[:count]
