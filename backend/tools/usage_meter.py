"""Per-request meter for LLM token usage in tool endpoints.

AIService records the real token counts Groq returns for every completion;
BaseToolView resets the meter when a request starts and reads it when it
writes the ToolUsage row, so each row carries real tokens, model and cost.
A contextvar keeps concurrent requests (threads) separate.
"""
from contextvars import ContextVar
from dataclasses import dataclass, field
from decimal import Decimal

_meter: ContextVar['Meter | None'] = ContextVar('tool_usage_meter', default=None)


@dataclass
class Meter:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: Decimal = Decimal('0')
    calls: int = 0
    models: list = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @property
    def model(self) -> str:
        # Most tools make one call; if several models were used, join them.
        return ','.join(dict.fromkeys(self.models))[:64]


def reset() -> Meter:
    meter = Meter()
    _meter.set(meter)
    return meter


def current() -> 'Meter | None':
    return _meter.get()


def record(provider: str, model: str, prompt_tokens, completion_tokens) -> None:
    """Add one completion's usage. No-op outside a metered request."""
    meter = _meter.get()
    if meter is None:
        return
    from agents.llm import estimate_cost_usd

    prompt_tokens = int(prompt_tokens or 0)
    completion_tokens = int(completion_tokens or 0)
    meter.prompt_tokens += prompt_tokens
    meter.completion_tokens += completion_tokens
    meter.cost_usd += estimate_cost_usd(provider, model, prompt_tokens, completion_tokens)
    meter.calls += 1
    if model:
        meter.models.append(model)


def record_completion(provider: str, model: str, completion) -> None:
    """Record usage from an OpenAI/Groq-style completion object, if it has any."""
    usage = getattr(completion, 'usage', None)
    if usage is None:
        return
    record(provider, getattr(completion, 'model', None) or model,
           getattr(usage, 'prompt_tokens', 0), getattr(usage, 'completion_tokens', 0))
