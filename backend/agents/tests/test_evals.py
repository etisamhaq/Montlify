"""The eval harness itself (#22), tested offline with the fake router."""

from __future__ import annotations

import pytest
from django.core.management import call_command

from agents.evals.checks import RunRecord, run_checks
from agents.evals.harness import Case, CaseFileError, load_cases, run_cases
from agents.llm import ToolCall
from agents.models import AgentRun, Conversation

from .conftest import FakeRouterScript


def _record(**kw):
    base = dict(status='completed', final_text='The capital is Canberra.', tool_calls=[])
    base.update(kw)
    return RunRecord(**base)


def _failed(results):
    return {r.name for r in results if not r.passed}


def test_rule_checks():
    rec = _record(tool_calls=[{'name': 'web_search', 'arguments': {'query': 'x'}}])
    assert _failed(run_checks(rec, {
        'answer_contains_any': ['canberra'], 'tools_any': ['web_search'], 'max_tool_calls': 1,
    }, prompt='q')) == set()
    assert _failed(run_checks(rec, {
        'no_tools': True, 'answer_contains_all': ['Sydney'], 'answer_not_contains': ['Canberra'],
    }, prompt='q')) == {'no_tools', 'answer_contains_all', 'answer_not_contains'}


def test_default_checks_catch_failed_runs_and_repeats():
    rec = _record(status='no_answer', tool_calls=[
        {'name': 'web_search', 'arguments': {'query': 'a'}},
        {'name': 'web_search', 'arguments': {'query': 'a'}},
    ])
    assert _failed(run_checks(rec, {}, prompt='q')) == {'status', 'no_duplicate_calls'}


def test_script_check_for_urdu():
    assert _failed(run_checks(_record(final_text='پانی صحت کے لیے اچھا ہے'), {'script': 'arabic'}, prompt='q')) == set()
    assert _failed(run_checks(_record(final_text='Water is good'), {'script': 'arabic'}, prompt='q')) == {'script'}


def test_judge_parses_the_verdict_and_can_be_skipped(fake_router):
    fake_router.script = [FakeRouterScript(content='```json\n{"pass": false, "reason": "no sources"}\n```')]
    results = run_checks(_record(), {'judge': 'cites sources'}, prompt='q', router=fake_router)
    judge = next(r for r in results if r.name == 'judge')
    assert judge.passed is False and judge.detail == 'no sources'

    skipped = run_checks(_record(), {'judge': 'x'}, prompt='q', router=fake_router, use_judge=False)
    assert next(r for r in skipped if r.name == 'judge').skipped


def test_the_shipped_cases_file_is_valid():
    cases = load_cases()
    assert len(cases) >= 15
    assert len({c.id for c in cases}) == len(cases)


def test_unknown_checks_are_rejected(tmp_path):
    path = tmp_path / 'cases.yaml'
    path.write_text('cases:\n  - id: a\n    prompt: hi\n    expect:\n      answer_has: [x]\n')
    with pytest.raises(CaseFileError):
        load_cases(path)


@pytest.mark.django_db
def test_harness_runs_the_real_runner_and_leaves_no_rows(fake_router):
    from agents.registry import AgentTool, registry

    registry.register(AgentTool(
        name='echo', description='Echo', handler=lambda text: text,
        parameters={'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']},
    ))
    case = Case(id='echo-case', prompt='echo hi', expect={'tools_called': ['echo'], 'answer_contains_any': ['hi']})
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='echo', arguments={'text': 'hi'})]),
        FakeRouterScript(content='You said hi.'),
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='echo', arguments={'text': 'hi'})]),
        FakeRouterScript(content='Nope.'),
    ]
    report = run_cases([case], k=2, router=fake_router, use_judge=False)

    assert report.attempts == 2
    assert report.pass_rate == 0.5
    assert report.pass_hat_k == 0.0  # flaky: passed once out of two
    assert report.results[0].attempts[0].record.tool_names == ['echo']
    assert AgentRun.objects.count() == 0 and Conversation.objects.count() == 0


@pytest.mark.django_db
def test_command_exits_non_zero_below_threshold(fake_router, tmp_path, monkeypatch):
    monkeypatch.setattr('agents.llm.get_router', lambda: fake_router)
    path = tmp_path / 'cases.yaml'
    path.write_text('cases:\n  - id: capital\n    prompt: Capital of France?\n    expect:\n      answer_contains_any: [Paris]\n')
    fake_router.script = [FakeRouterScript(content='It is Lyon.')]
    with pytest.raises(SystemExit) as exc:
        call_command('run_agent_evals', cases_file=str(path), no_judge=True, json_path=str(tmp_path / 'r.json'))
    assert exc.value.code == 1
    assert (tmp_path / 'r.json').exists()

    fake_router.script = [FakeRouterScript(content='Paris.')]
    call_command('run_agent_evals', cases_file=str(path), no_judge=True)  # passes: no exit


@pytest.mark.django_db
def test_export_eval_candidates_lists_bad_runs(user, capsys):
    conv = Conversation.objects.create(user=user, title='t')
    AgentRun.objects.create(user=user, conversation=conv, user_input='compare three laptops', status='no_answer')
    AgentRun.objects.create(user=user, conversation=conv, user_input='fine run', status='completed')
    call_command('export_eval_candidates')
    out = capsys.readouterr().out
    assert 'compare three laptops' in out and 'fine run' not in out
