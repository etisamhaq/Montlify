"""End-to-end smoke test: one agent chat over real HTTP.

The other agent tests use Django's test client, which calls the view directly
and skips the WSGI server. This test starts Django's live server (built on
the same ``wsgiref`` code as ``manage.py runserver``), signs in with a real
JWT, streams a chat that calls a tool, and reads the SSE events off the
socket. It catches bugs that only appear when the pieces meet, such as a
response header the server rejects. The LLM is scripted (``fake_router``), so
it needs no API key and makes no network calls outside localhost.
"""
from __future__ import annotations

import json

import pytest
import requests

from agents.llm import ToolCall
from agents.models import AgentRun
from agents.registry import AgentTool, registry

from .conftest import FakeRouterScript


def _parse_sse(lines):
    """Yield (event, data) pairs from an iterator of decoded SSE lines."""
    event, data = None, []
    for line in lines:
        if line == '':
            if event:
                yield event, json.loads('\n'.join(data)) if data else None
            event, data = None, []
        elif line.startswith(':'):
            continue  # heartbeat comment
        elif line.startswith('event:'):
            event = line[len('event:'):].strip()
        elif line.startswith('data:'):
            data.append(line[len('data:'):].lstrip())


@pytest.mark.django_db(transaction=True)
def test_agent_chat_streams_over_real_http(live_server, user, fake_router):
    from accounts.tokens import issue_tokens

    registry.register(AgentTool(
        name='echo_tool', description='Echo the text back',
        parameters={'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']},
        handler=lambda text: f'echoed:{text}',
    ))
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='echo_tool', arguments={'text': 'ping'})],
                         finish_reason='tool_calls'),
        FakeRouterScript(content='The tool said echoed:ping.', finish_reason='stop'),
    ]

    token = str(issue_tokens(user).access_token)
    resp = requests.post(
        f'{live_server.url}/api/agents/chat/stream/',
        json={'message': 'Say ping through the echo tool'},
        headers={'Authorization': f'Bearer {token}', 'Accept': 'text/event-stream'},
        stream=True, timeout=30,
    )
    assert resp.status_code == 200, resp.text[:500]
    assert resp.headers['Content-Type'].startswith('text/event-stream')

    events = list(_parse_sse(resp.iter_lines(decode_unicode=True)))
    names = [e for e, _ in events]
    for expected in ('conversation', 'run_start', 'tool_call', 'tool_result', 'message_end', 'done'):
        assert expected in names, f'missing {expected!r} in {names}'

    tool_result = next(d for e, d in events if e == 'tool_result')
    assert tool_result['result'] == 'echoed:ping' or 'echoed:ping' in json.dumps(tool_result['result'])

    done = next(d for e, d in events if e == 'done')
    assert done['status'] == 'completed'
    assert done['final_output'] == 'The tool said echoed:ping.'

    run = AgentRun.objects.get(id=done['run_id'])
    assert run.status == 'completed'
    assert run.final_output == 'The tool said echoed:ping.'
