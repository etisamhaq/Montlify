"""Sync ↔ async bridge to the in-process FastMCP server.

The FastMCP ``Client`` is async-only, but the agent runner executes inside a
synchronous WSGI/gunicorn request. We run a single background event loop in a
daemon thread and submit coroutines to it, so synchronous callers can:

- ``list_tool_specs()`` — discover the MCP tools (name, description, schema);
- ``call_tool(name, args)`` — execute a tool via a real in-memory MCP round-trip.

A fresh in-memory ``Client`` session is opened per operation. In-memory
transport has no network/subprocess, so this is cheap and avoids juggling an
async session's lifetime from sync code.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_loop: Optional[asyncio.AbstractEventLoop] = None
_loop_lock = threading.Lock()


def _background_loop() -> asyncio.AbstractEventLoop:
    global _loop
    if _loop is None:
        with _loop_lock:
            if _loop is None:
                loop = asyncio.new_event_loop()
                threading.Thread(
                    target=loop.run_forever, daemon=True, name='mcp-loop'
                ).start()
                _loop = loop
    return _loop


def _run(coro, timeout: Optional[float] = None):
    """Run a coroutine on the background loop and block for its result."""
    future = asyncio.run_coroutine_threadsafe(coro, _background_loop())
    return future.result(timeout=timeout)


def _client():
    from fastmcp import Client

    from ..mcp_server import get_mcp_server

    return Client(get_mcp_server())


def list_tool_specs() -> List[Dict[str, Any]]:
    """Return ``[{name, description, inputSchema}, ...]`` from the MCP server."""

    async def _inner():
        async with _client() as client:
            tools = await client.list_tools()
            return [
                {
                    'name': t.name,
                    'description': t.description or '',
                    'inputSchema': getattr(t, 'inputSchema', None) or {'type': 'object', 'properties': {}},
                }
                for t in tools
            ]

    return _run(_inner(), timeout=30)


def call_tool(name: str, arguments: Optional[Dict[str, Any]] = None, timeout: Optional[float] = 60,
              context=None) -> Any:
    """Execute an MCP tool and return its (deserialized) result.

    ``context`` (a ``registry.ToolContext``) is made available to the tool via
    ``registry.current_tool_context()``. It is set inside the coroutine, so
    the server tasks the in-memory client starts inherit it, and concurrent
    calls never see each other's context.
    """
    from ..registry import _CURRENT_CONTEXT

    async def _inner():
        _CURRENT_CONTEXT.set(context)
        async with _client() as client:
            result = await client.call_tool(name, arguments or {})
            return _extract_result(result)

    return _run(_inner(), timeout=timeout)


def _extract_result(result: Any) -> Any:
    """Pull a JSON-friendly value out of a FastMCP CallToolResult."""
    # Structured/deserialized return value (preferred).
    data = getattr(result, 'data', None)
    if data is not None:
        return data
    structured = getattr(result, 'structured_content', None)
    if structured is not None:
        # FastMCP wraps bare return values as {"result": <value>}.
        if isinstance(structured, dict) and set(structured.keys()) == {'result'}:
            return structured['result']
        return structured
    content = getattr(result, 'content', None)
    if content:
        texts = [getattr(block, 'text', None) for block in content]
        texts = [t for t in texts if t]
        if texts:
            return '\n'.join(texts)
    return None
