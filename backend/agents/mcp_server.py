"""In-process FastMCP server exposing Montlify's AI tools.

The chat agent's tools live here as a real MCP server. Each tool wraps an
existing handler (see :mod:`agents.tool_bindings`, which in turn calls
``tools.ai_service.AIService``). The agent runner talks to this server through
the FastMCP **in-memory client** (:mod:`agents.services.mcp_bridge`) — a genuine
MCP round-trip with no separate process or network, which keeps it viable on the
free tier.

The server is built lazily so ``fastmcp`` (and its Starlette/uvicorn deps) are
only imported the first time an agent chat actually runs, not at Django boot.
"""

from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)

_server = None
_built_names = None
_lock = threading.Lock()


def get_mcp_server():
    """Return the process-wide FastMCP server, (re)building it when the tool
    registry changes.

    In production the registry is populated once at boot, so this builds a
    single cached server. Tests register ad-hoc tools, so we rebuild when the
    set of registered tool names changes to keep the MCP server in sync.
    """
    global _server, _built_names
    from .registry import registry

    current = tuple(sorted(registry.names()))
    if _server is not None and _built_names == current:
        return _server
    with _lock:
        current = tuple(sorted(registry.names()))
        if _server is None or _built_names != current:
            _server = _build_server()
            _built_names = current
    return _server


def reset_mcp_server():
    """Drop the cached server so it rebuilds from the current registry.

    Used by tests (which register ad-hoc tools, sometimes reusing a name with a
    different handler) — the name-set check in ``get_mcp_server`` can't detect a
    handler swap under an unchanged name, so tests reset explicitly.
    """
    global _server, _built_names
    with _lock:
        _server = None
        _built_names = None


def _build_server():
    from fastmcp import FastMCP

    # Importing tool_bindings runs its @register_tool decorators, populating the
    # in-process registry we mirror into the MCP server.
    from . import tool_bindings  # noqa: F401
    from .registry import registry

    server = FastMCP(name='Montlify Tools')

    count = 0
    for tool in registry.all():
        try:
            # Apply the @mcp.tool decorator programmatically. FastMCP infers the
            # input schema from the handler's typed signature; we override the
            # name/description to match the curated catalogue.
            server.tool(name=tool.name, description=tool.description)(tool.handler)
            count += 1
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning('Failed to register MCP tool %s: %s', tool.name, exc)

    logger.info('FastMCP server built with %d tools', count)
    return server
