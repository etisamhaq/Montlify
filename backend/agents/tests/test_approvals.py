"""Approvals (#24): risky tool calls wait for the user's OK."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import AuditEvent
from agents.llm import ToolCall
from agents.models import AgentRun, Conversation, PendingAction, Workflow
from agents.registry import AgentTool, registry
from agents.services.runner import AgentRunner
from agents.tasks import expire_pending_approvals

from .conftest import FakeRouterScript

pytestmark = pytest.mark.django_db

EMAIL_SCHEMA = {
    'type': 'object',
    'properties': {'to': {'type': 'string'}, 'body': {'type': 'string'}},
    'required': ['to', 'body'],
}


@pytest.fixture
def sent():
    """Register a 'send_email' tool that needs approval; returns what it sent."""
    outbox = []

    def send_email(to: str, body: str) -> dict:
        outbox.append({'to': to, 'body': body})
        return {'sent': True}

    registry.register(AgentTool(
        name='send_email', description='Send an email', parameters=EMAIL_SCHEMA,
        handler=send_email, side_effect='send',
    ))
    return outbox


def _client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


def _events(response):
    body = b''.join(response.streaming_content).decode('utf-8')
    out = []
    for frame in body.split('\n\n'):
        lines = dict(line.split(': ', 1) for line in frame.splitlines() if ': ' in line)
        if 'event' in lines and 'data' in lines:
            out.append({'type': lines['event'], 'data': json.loads(lines['data'])})
    return out


def _email_call(call_id='c1', to='landlord@example.com'):
    return ToolCall(id=call_id, name='send_email', arguments={'to': to, 'body': 'The heater is broken.'})


def _start(user, fake_router, sent):
    fake_router.script = [FakeRouterScript(content='Drafted it.', tool_calls=[_email_call()])]
    conv = Conversation.objects.create(user=user, title='t')
    events = list(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='email my landlord', stream=True,
    ))
    return conv, events


def test_tool_needing_approval_never_runs_without_it(user, fake_router, sent):
    conv, events = _start(user, fake_router, sent)

    assert sent == []
    approval = next(e for e in events if e['type'] == 'approval_required')['data']
    assert approval['tool'] == 'send_email'
    assert approval['arguments'] == {'to': 'landlord@example.com', 'body': 'The heater is broken.'}
    assert approval['reason'] == 'tool'
    assert events[-1]['type'] == 'done'
    assert events[-1]['data']['status'] == 'awaiting_approval'

    run = AgentRun.objects.get(conversation=conv)
    assert run.status == 'awaiting_approval'
    action = PendingAction.objects.get(run=run)
    assert action.status == 'pending' and action.expires_at > timezone.now()


def test_approve_then_resume_runs_the_tool_and_completes(user, fake_router, sent):
    conv, events = _start(user, fake_router, sent)
    action_id = next(e for e in events if e['type'] == 'approval_required')['data']['action_id']
    client = _client(user)

    res = client.post(f'/api/agents/chat/approvals/{action_id}/', {'decision': 'approve'}, format='json')
    assert res.status_code == 200 and res.json()['status'] == 'approved'
    assert sent == []  # deciding alone doesn't run it

    run = AgentRun.objects.get(conversation=conv)
    fake_router.script = [FakeRouterScript(content='Sent your email.')]
    resumed = _events(client.post(f'/api/agents/chat/runs/{run.id}/resume/', format='json'))

    assert sent == [{'to': 'landlord@example.com', 'body': 'The heater is broken.'}]
    assert resumed[-1]['data']['status'] == 'completed'
    run.refresh_from_db()
    assert run.status == 'completed' and run.final_output == 'Sent your email.'
    assert AuditEvent.objects.filter(action='agents.action_approved').count() == 1


def test_edited_arguments_are_validated_and_used(user, fake_router, sent):
    conv, events = _start(user, fake_router, sent)
    action_id = next(e for e in events if e['type'] == 'approval_required')['data']['action_id']
    client = _client(user)

    bad = client.post(f'/api/agents/chat/approvals/{action_id}/',
                      {'decision': 'approve', 'arguments': {'to': 'x@example.com'}}, format='json')
    assert bad.status_code == 409 and "'body' is required" in bad.json()['detail']

    edited = {'to': 'landlord@example.com', 'body': 'Hello, the heater is broken. Thanks!'}
    ok = client.post(f'/api/agents/chat/approvals/{action_id}/',
                     {'decision': 'approve', 'arguments': edited}, format='json')
    assert ok.status_code == 200 and ok.json()['edited_arguments'] == edited

    run = AgentRun.objects.get(conversation=conv)
    fake_router.script = [FakeRouterScript(content='Sent.')]
    _events(client.post(f'/api/agents/chat/runs/{run.id}/resume/', format='json'))
    assert sent == [edited]


def test_decline_tells_the_model_and_ends_gracefully(user, fake_router, sent):
    conv, events = _start(user, fake_router, sent)
    action_id = next(e for e in events if e['type'] == 'approval_required')['data']['action_id']
    client = _client(user)
    client.post(f'/api/agents/chat/approvals/{action_id}/', {'decision': 'deny'}, format='json')

    run = AgentRun.objects.get(conversation=conv)
    fake_router.script = [FakeRouterScript(content="OK, I didn't send it.")]
    resumed = _events(client.post(f'/api/agents/chat/runs/{run.id}/resume/', format='json'))

    assert sent == []
    result = next(e for e in resumed if e['type'] == 'tool_result')['data']['result']
    assert result['declined'] is True
    assert resumed[-1]['data']['status'] == 'completed'
    assert AuditEvent.objects.filter(action='agents.action_denied').count() == 1


def test_another_user_cannot_see_or_decide(user, fake_router, sent):
    conv, events = _start(user, fake_router, sent)
    action_id = next(e for e in events if e['type'] == 'approval_required')['data']['action_id']
    run = AgentRun.objects.get(conversation=conv)
    mallory = get_user_model().objects.create_user(email='mallory@example.com', password='pw12345!')
    client = _client(mallory)

    assert client.get('/api/agents/chat/approvals/').json()['results'] == []
    res = client.post(f'/api/agents/chat/approvals/{action_id}/', {'decision': 'approve'}, format='json')
    assert res.status_code == 404
    assert client.post(f'/api/agents/chat/runs/{run.id}/resume/', format='json').status_code == 404
    assert PendingAction.objects.get(pk=action_id).status == 'pending'
    assert sent == []


def test_resume_is_refused_until_decided_and_only_once(user, fake_router, sent):
    conv, events = _start(user, fake_router, sent)
    action_id = next(e for e in events if e['type'] == 'approval_required')['data']['action_id']
    run = AgentRun.objects.get(conversation=conv)
    client = _client(user)

    assert client.post(f'/api/agents/chat/runs/{run.id}/resume/', format='json').status_code == 409
    client.post(f'/api/agents/chat/approvals/{action_id}/', {'decision': 'approve'}, format='json')
    again = client.post(f'/api/agents/chat/approvals/{action_id}/', {'decision': 'deny'}, format='json')
    assert again.status_code == 409

    fake_router.script = [FakeRouterScript(content='Sent.')]
    _events(client.post(f'/api/agents/chat/runs/{run.id}/resume/', format='json'))
    assert client.post(f'/api/agents/chat/runs/{run.id}/resume/', format='json').status_code == 409
    assert len(sent) == 1


def test_pending_actions_expire_and_count_as_declined(user, fake_router, sent):
    conv, _ = _start(user, fake_router, sent)
    run = AgentRun.objects.get(conversation=conv)
    PendingAction.objects.filter(run=run).update(expires_at=timezone.now() - timedelta(minutes=1))

    assert expire_pending_approvals.run() == {'expired': 1, 'runs_closed': 1}
    run.refresh_from_db()
    action = PendingAction.objects.get(run=run)
    assert action.status == 'expired'
    assert run.status == 'cancelled' and 'expired' in run.error_message
    assert sent == []
    res = _client(user).post(f'/api/agents/chat/approvals/{action.id}/', {'decision': 'approve'}, format='json')
    assert res.status_code == 409
    assert AuditEvent.objects.filter(action='agents.action_expired').count() == 1


def test_a_new_message_declines_what_was_pending(user, fake_router, sent):
    conv, _ = _start(user, fake_router, sent)
    run = AgentRun.objects.get(conversation=conv)
    fake_router.script = [FakeRouterScript(content='Sure, something else.')]
    res = _client(user).post('/api/agents/chat/stream/', {
        'conversation_id': str(conv.id), 'message': 'never mind, do something else',
    }, format='json')
    events = _events(res)

    assert events[-1]['data']['status'] == 'completed'
    run.refresh_from_db()
    assert run.status == 'cancelled'
    assert PendingAction.objects.get(run=run).status == 'denied'
    # The unanswered tool call got a placeholder result, so the provider
    # accepted the history.
    sent_messages = fake_router.seen_calls[-1]['messages']
    assert any(m.get('role') == 'tool' and m.get('tool_call_id') == 'c1' for m in sent_messages)
    assert sent == []


def test_approval_list_restores_the_card_for_a_conversation(user, fake_router, sent):
    conv, _ = _start(user, fake_router, sent)
    data = _client(user).get(f'/api/agents/chat/approvals/?conversation={conv.id}').json()
    assert len(data['results']) == 1
    assert data['results'][0]['tool'] == 'send_email'
    assert data['results'][0]['reason_text']


def test_workflows_refuse_tools_that_need_approval(user, sent):
    from agents.services.workflow_runner import WorkflowRunner

    wf = Workflow.objects.create(slug='mailer', name='Mailer', spec={
        'steps': [{'id': 's1', 'tool': 'send_email', 'args': {'to': 'a@b.c', 'body': 'hi'}}],
    })
    events = list(WorkflowRunner().run(workflow=wf, user=user, inputs={}))
    assert events[-1]['data']['status'] == 'failed'
    assert 'needs approval' in next(e for e in events if e['type'] == 'error')['data']['message']
    assert sent == []


def test_side_effect_must_be_known():
    with pytest.raises(ValueError):
        AgentTool(name='x', description='x', parameters={}, handler=lambda: None, side_effect='delete')
