"""Validated model facade for openJiuwen 0.1.18."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any

from nova.jiuwen.agent_adapter import assert_live_available
from nova.settings import settings


@dataclass(frozen=True, slots=True)
class ModelCallResult:
    content: Any
    provider: str
    model: str
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: float
    request_id: str | None
    retries: int


PROVIDER_MAP = {
    "openai": "OpenAI",
    "openai_compatible": "OpenAI",
    "openrouter": "OpenRouter",
    "anthropic": "Anthropic",
    "dashscope": "DashScope",
    "deepseek": "DeepSeek",
    "siliconflow": "SiliconFlow",
    "moonshot": "Moonshot",
    "minimax": "MiniMax",
    "zhipu": "Zhipu",
}


def _structured_content(response: Any, schema: type | None) -> Any:
    content = getattr(response, "parser_content", None)
    if content is None:
        content = getattr(response, "content", response)
    if schema is None:
        return content
    if isinstance(content, schema):
        return content
    if isinstance(content, str):
        return schema.model_validate(json.loads(content))
    return schema.model_validate(content)


async def invoke_model(
    role: str,
    messages: list[dict[str, Any]],
    schema: type | None = None,
    temperature: float | None = None,
) -> ModelCallResult:
    """Invoke the configured model using only public 0.1.18 APIs.

    No credential value is logged or persisted. Role is attached only as a
    message name for trace attribution.
    """
    assert_live_available()
    from openjiuwen.core.foundation.llm import Model, ModelClientConfig, ModelRequestConfig

    provider = PROVIDER_MAP.get(settings.provider.lower(), settings.provider)
    client_kwargs: dict[str, Any] = {
        "client_provider": provider,
        "api_key": os.environ["NOVA_LLM_API_KEY"],
        "max_retries": 1,
    }
    if settings.api_base:
        client_kwargs["api_base"] = settings.api_base
    client = ModelClientConfig(**client_kwargs)
    request = ModelRequestConfig(model=settings.model, temperature=temperature)
    model = Model(model_client_config=client, model_config=request)
    attributed = [dict(item) for item in messages]
    if attributed:
        attributed[-1].setdefault("name", role)
    started = time.perf_counter()
    response = await model.invoke(attributed, temperature=temperature, model=settings.model)
    elapsed = (time.perf_counter() - started) * 1000
    usage = getattr(response, "usage_metadata", None)
    return ModelCallResult(
        content=_structured_content(response, schema),
        provider=settings.provider,
        model=getattr(response, "response_model", None) or settings.model,
        input_tokens=getattr(usage, "input_tokens", None),
        output_tokens=getattr(usage, "output_tokens", None),
        latency_ms=round(elapsed, 3),
        request_id=getattr(response, "response_id", None),
        retries=0,
    )
