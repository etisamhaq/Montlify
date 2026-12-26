"""
Global registry of agent tools.

A *tool* is anything the planner can call by name with structured arguments.
We deliberately keep the data model small and decoupled from Django models so
tools can be registered from anywhere (including third-party plugins later).

Each tool exposes:

- ``name``        — unique snake_case identifier passed to the LLM.
- ``description`` — human-readable + LLM-readable purpose statement.
- ``parameters``  — JSON Schema describing the arguments object.
- ``handler``     — Python callable executed by the runner.
- ``category``    — used for grouping in the UI.
- ``is_premium``  — whether the tool requires a Pro subscription.
- ``timeout_s``   — per-call timeout (default 60s).
- ``side_effect`` — what the tool changes outside the run: ``'none'`` (only
  reads or generates text), ``'write'`` (saves or changes something, e.g. a
  calendar event) or ``'send'`` (sends something to other people, e.g. an
  email or a post).
- ``requires_approval`` — the user must approve each call before it runs
  (see ``services.approvals``). Implied for ``'send'`` tools.
- ``reads_untrusted`` — returns content from outside that anyone could have
  written (web pages, search results, emails, shared files). Such content can
  hide instructions aimed at the agent; see ``services.taint``.
- ``reads_private`` — returns the user's private data (their files, inbox,
  memory).
- ``egress`` — can carry data out of Montlify (a search query or URL the tool
  sends to a third party counts).

The registry is lock-protected so registration can happen during app boot
from multiple gunicorn workers without races.
"""

from __future__ import annotations

import contextlib
import contextvars

import copy
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

# Numeric/boolean JSON-Schema types that Groq's Llama models routinely emit as
# quoted strings (e.g. ``"5"`` instead of ``5``). Groq validates a tool call's
# arguments against the schema we send *during generation* and rejects the whole
# call on a type mismatch ("expected integer, but got string"), which surfaces to
# the user as a generic failure. We widen these types to also accept ``string`` so
# the call passes validation; the value is coerced back to its real type before
# the handler runs (see ``services.tool_guard.coerce_arguments``).
_WIDEN_TYPES = {'integer', 'number', 'boolean'}


def _relax_schema_types(node: Any) -> Any:
    """Recursively widen scalar ``type`` declarations to also accept ``string``.

    Walks ``properties``/``items`` and the ``anyOf``/``oneOf``/``allOf``
    combinators so nested parameters are covered too. Returns a new structure;
    the caller's schema is never mutated.
    """
    if isinstance(node, list):
        return [_relax_schema_types(item) for item in node]
    if not isinstance(node, dict):
        return node

    out: Dict[str, Any] = {}
    for key, value in node.items():
        if key == 'type' and isinstance(value, str) and value in _WIDEN_TYPES:
            out[key] = [value, 'string']
        elif key in ('properties', 'items', 'anyOf', 'oneOf', 'allOf', 'prefixItems'):
            out[key] = _relax_schema_types(value)
        elif isinstance(value, (dict, list)):
            out[key] = _relax_schema_types(value)
        else:
            out[key] = value
    return out


SIDE_EFFECTS = ('none', 'write', 'send')


@dataclass(frozen=True)
class ToolContext:
    """Runtime context passed to every tool handler.

    Handlers should never reach for global state — everything they need to
    serve a request is in this immutable object.
    """

    user: Any  # auth User instance, or None for system runs
    conversation_id: Optional[str] = None
    run_id: Optional[str] = None
    request_id: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


# The context of the tool call in progress. Tools run inside the in-process
# MCP server (a background event loop), so the runner can't pass the user as
# an argument; it sets this context variable around the call instead
# (``services.mcp_bridge.call_tool``). Personal tools read it with
# ``current_tool_context()``.
_CURRENT_CONTEXT: 'contextvars.ContextVar[Optional[ToolContext]]' = contextvars.ContextVar(
    'agent_tool_context', default=None,
)


def current_tool_context() -> Optional[ToolContext]:
    return _CURRENT_CONTEXT.get()


@contextlib.contextmanager
def tool_context(ctx: Optional[ToolContext]):
    """Set the current tool context for code running in this thread."""
    token = _CURRENT_CONTEXT.set(ctx)
    try:
        yield ctx
    finally:
        _CURRENT_CONTEXT.reset(token)


def require_user():
    """The user the current tool call runs for. Raises if there is none
    (a tool that needs a user was called outside an agent run)."""
    ctx = _CURRENT_CONTEXT.get()
    user = getattr(ctx, 'user', None)
    if user is None or not getattr(user, 'is_authenticated', False):
        raise PermissionError('This tool needs a signed-in user.')
    return user


@dataclass
class AgentTool:
    name: str
    description: str
    parameters: Dict[str, Any]
    handler: Callable[..., Any]
    category: str = 'general'
    is_premium: bool = False
    timeout_s: int = 60
    requires_auth: bool = True
    side_effect: str = 'none'  # 'none' | 'write' | 'send'
    requires_approval: bool = False
    reads_untrusted: bool = False
    reads_private: bool = False
    egress: bool = False
    # Personal tools (memory, My Files, connectors) are offered to every agent,
    # even one that limits its tools, because they act on the user's own data.
    core: bool = False
    # Optional ``available(user) -> bool``: hide the tool from users it can't
    # help (no files uploaded, no account connected), saving prompt tokens.
    available: Optional[Callable[[Any], bool]] = None
    # Run in the request thread instead of through the in-process MCP server.
    # Needed by tools that use the database: the MCP server runs handlers on
    # its own event-loop thread, where Django refuses database access.
    direct: bool = False

    def is_available_for(self, user) -> bool:
        if self.available is None:
            return True
        try:
            return bool(self.available(user))
        except Exception:  # noqa: BLE001 - a broken check hides the tool
            return False

    def __post_init__(self) -> None:
        if self.side_effect not in SIDE_EFFECTS:
            raise ValueError(f'side_effect must be one of {SIDE_EFFECTS}, got {self.side_effect!r}')

    @property
    def needs_approval(self) -> bool:
        """Every call needs the user's OK: tools that send things to other
        people always do, other tools when they opt in."""
        return self.requires_approval or self.side_effect == 'send'

    def to_openai_function(self) -> Dict[str, Any]:
        """Render the tool in the OpenAI/Groq function-calling schema.

        Numeric/boolean parameter types are widened to also accept ``string``
        so Groq doesn't reject the model's string-encoded numbers at generation
        time; the values are coerced back before the handler runs.
        """
        return {
            'type': 'function',
            'function': {
                'name': self.name,
                'description': self.description,
                'parameters': _relax_schema_types(copy.deepcopy(self.parameters)),
            },
        }


class ToolRegistry:
    """Thread-safe in-process tool registry."""

    def __init__(self) -> None:
        self._tools: Dict[str, AgentTool] = {}
        self._lock = threading.RLock()

    # ─── mutation ─────────────────────────────────────────────────────
    def register(self, tool: AgentTool) -> AgentTool:
        with self._lock:
            self._tools[tool.name] = tool
        return tool

    def unregister(self, name: str) -> None:
        with self._lock:
            self._tools.pop(name, None)

    def clear(self) -> None:
        """Empty the registry — used in tests."""
        with self._lock:
            self._tools.clear()

    # ─── access ───────────────────────────────────────────────────────
    def get(self, name: str) -> Optional[AgentTool]:
        with self._lock:
            return self._tools.get(name)

    def __contains__(self, name: str) -> bool:
        with self._lock:
            return name in self._tools

    def names(self) -> List[str]:
        with self._lock:
            return sorted(self._tools.keys())

    def all(self) -> List[AgentTool]:
        with self._lock:
            return list(self._tools.values())

    def filter(self, *, allow_premium: bool = True, category: Optional[str] = None) -> List[AgentTool]:
        """Return tools matching the gating criteria.

        ``allow_premium=False`` is used for free-tier users.
        """
        with self._lock:
            tools = list(self._tools.values())
        if not allow_premium:
            tools = [t for t in tools if not t.is_premium]
        if category:
            tools = [t for t in tools if t.category == category]
        return tools

    def to_openai_functions(self, *, allow_premium: bool = True) -> List[Dict[str, Any]]:
        return [t.to_openai_function() for t in self.filter(allow_premium=allow_premium)]


# ─── module-level singleton ───────────────────────────────────────────────
registry = ToolRegistry()


def register_tool(
    name: str,
    description: str,
    parameters: Dict[str, Any],
    *,
    category: str = 'general',
    is_premium: bool = False,
    timeout_s: int = 60,
    requires_auth: bool = True,
    side_effect: str = 'none',
    requires_approval: bool = False,
    reads_untrusted: bool = False,
    reads_private: bool = False,
    egress: bool = False,
    core: bool = False,
    available: Optional[Callable[[Any], bool]] = None,
    direct: bool = False,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator for declaring a new tool.

    Example::

        @register_tool(
            name='paraphrase_text',
            description='Rewrite text in a given style.',
            parameters={...},
            category='writing',
        )
        def paraphrase(text: str, mode: str = 'standard', *, ctx: ToolContext) -> str:
            ...
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        tool = AgentTool(
            name=name,
            description=description,
            parameters=parameters,
            handler=func,
            category=category,
            is_premium=is_premium,
            timeout_s=timeout_s,
            requires_auth=requires_auth,
            side_effect=side_effect,
            requires_approval=requires_approval,
            reads_untrusted=reads_untrusted,
            reads_private=reads_private,
            egress=egress,
            core=core,
            available=available,
            direct=direct,
        )
        registry.register(tool)
        func.__agent_tool__ = tool  # type: ignore[attr-defined]
        return func

    return decorator
