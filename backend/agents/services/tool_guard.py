"""Checks a tool call's arguments before the tool runs.

Models get tool arguments wrong in a few predictable ways: numbers and
booleans sent as strings, arguments that are not valid JSON, missing required
fields, values outside an enum, or extra fields the tool does not take. Running
the tool anyway fails somewhere deep inside it with an unhelpful error.

``prepare_arguments`` fixes what it safely can (type coercion, dropping
unknown fields) and validates the rest against the tool's JSON Schema. When the
arguments are still invalid it returns a short, specific error that the runner
sends back to the model as the tool result, so the model can correct the call
on its next step.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..registry import AgentTool

# Arguments the LLM layer could not parse as JSON arrive under this key
# (see GroqProvider / OpenAIProvider tool-call parsing).
RAW_ARGS_KEY = '__raw__'

_MAX_ERRORS = 3


@dataclass
class PreparedArgs:
    arguments: Dict[str, Any]
    error: Optional[str] = None
    dropped: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.error is None


def coerce_arguments(tool: AgentTool, args: Dict[str, Any]) -> Dict[str, Any]:
    """Convert string-encoded numbers and booleans to their declared type.

    Groq's Llama models often emit ``"5"`` or ``"true"``. The schema sent to
    the model is widened to accept strings (``registry._relax_schema_types``)
    so the provider doesn't reject the call; here the value gets its real type
    back before validation and execution.
    """
    props = (tool.parameters or {}).get('properties') or {}
    out: Dict[str, Any] = {}
    for key, value in (args or {}).items():
        spec = props.get(key) or {}
        types = spec.get('type')
        wanted = types if isinstance(types, list) else [types]
        if isinstance(value, str):
            text = value.strip()
            try:
                if 'integer' in wanted:
                    out[key] = int(text)
                    continue
                if 'number' in wanted:
                    out[key] = float(text)
                    continue
            except ValueError:
                pass
            if 'boolean' in wanted and text.lower() in ('true', 'false'):
                out[key] = text.lower() == 'true'
                continue
        out[key] = value
    return out


def _describe(error) -> str:
    where = '.'.join(str(p) for p in error.absolute_path)
    if error.validator == 'required':
        return error.message.replace("' is a required property", "' is required")
    if where:
        return f'{where}: {error.message}'
    return error.message


def prepare_arguments(tool: AgentTool, args: Any) -> PreparedArgs:
    """Coerce, clean and validate ``args`` for ``tool``."""
    if isinstance(args, dict) and RAW_ARGS_KEY in args:
        return PreparedArgs(
            arguments={},
            error='The arguments were not valid JSON. Send a JSON object that matches the tool\'s parameters.',
        )
    if not isinstance(args, dict):
        return PreparedArgs(arguments={}, error='The arguments must be a JSON object.')

    schema = tool.parameters or {'type': 'object', 'properties': {}}
    props = schema.get('properties') or {}

    coerced = coerce_arguments(tool, args)
    # Extra fields would make the handler fail with a TypeError; the model
    # usually adds them by mistake, so drop them instead of failing the call.
    dropped: List[str] = []
    if props and schema.get('additionalProperties') is not True:
        for key in list(coerced):
            if key not in props:
                dropped.append(key)
                coerced.pop(key)

    try:
        from jsonschema import Draft202012Validator
    except ImportError:  # pragma: no cover - jsonschema ships with the MCP stack
        return PreparedArgs(arguments=coerced, dropped=dropped)

    errors = sorted(
        Draft202012Validator(schema).iter_errors(coerced),
        key=lambda e: list(e.absolute_path),
    )
    if errors:
        details = '; '.join(_describe(e) for e in errors[:_MAX_ERRORS])
        return PreparedArgs(
            arguments=coerced,
            error=f'Invalid arguments for {tool.name}: {details}.',
            dropped=dropped,
        )
    return PreparedArgs(arguments=coerced, dropped=dropped)


def invalid_arguments_result(tool: AgentTool, prepared: PreparedArgs, *, retry_allowed: bool) -> Dict[str, Any]:
    """The tool result the model sees when its arguments were rejected."""
    schema = tool.parameters or {}
    result: Dict[str, Any] = {
        'error': prepared.error,
        'expected': {
            'required': schema.get('required') or [],
            'properties': {
                name: {k: v for k, v in spec.items() if k in ('type', 'enum', 'minimum', 'maximum')}
                for name, spec in (schema.get('properties') or {}).items()
            },
        },
    }
    if retry_allowed:
        result['hint'] = 'Fix the arguments and call the tool again.'
    else:
        result['hint'] = (
            'The arguments were invalid again. Do not call this tool again in this run; '
            'answer with what you have.'
        )
    return result
