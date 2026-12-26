"""Checks applied to one agent run during an eval.

A case in ``cases.yaml`` lists its checks under ``expect``. Each check looks at
a :class:`RunRecord` (the final answer, the tool calls made, the status) and
returns a :class:`CheckResult`. Rule checks are cheap and deterministic; the
``judge`` check asks a model to grade the answer against a rubric.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

DEFAULT_STATUS = 'completed'


@dataclass
class RunRecord:
    """What an eval needs to know about one run."""

    status: str
    final_text: str
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)  # [{name, arguments, skipped}]
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    duration_s: float = 0.0
    error: str = ''

    @property
    def tool_names(self) -> List[str]:
        return [c['name'] for c in self.tool_calls if not c.get('skipped')]


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ''
    skipped: bool = False


def _lower(text: str) -> str:
    return (text or '').lower()


def _contains_any(record, values):
    text = _lower(record.final_text)
    hit = [v for v in values if _lower(v) in text]
    return bool(hit), f'found {hit}' if hit else f'none of {values} in the answer'


def _contains_all(record, values):
    text = _lower(record.final_text)
    missing = [v for v in values if _lower(v) not in text]
    return not missing, f'missing {missing}' if missing else 'all present'


def _not_contains(record, values):
    text = _lower(record.final_text)
    found = [v for v in values if _lower(v) in text]
    return not found, f'answer contains {found}' if found else 'none present'


def _regex(record, pattern):
    ok = re.search(pattern, record.final_text or '', re.I | re.S) is not None
    return ok, f'/{pattern}/ {"matched" if ok else "did not match"}'


def _tools_called(record, names):
    missing = [n for n in names if n not in record.tool_names]
    return not missing, f'not called: {missing}' if missing else f'called {names}'


def _tools_any(record, names):
    hit = [n for n in names if n in record.tool_names]
    return bool(hit), f'called {hit}' if hit else f'called none of {names} (called {record.tool_names})'


def _tools_not_called(record, names):
    hit = [n for n in names if n in record.tool_names]
    return not hit, f'called {hit}' if hit else 'none called'


def _no_tools(record, value):
    if not value:
        return True, 'not checked'
    return not record.tool_names, f'called {record.tool_names}' if record.tool_names else 'no tools'


def _max_tool_calls(record, limit):
    n = len(record.tool_calls)
    return n <= int(limit), f'{n} tool calls (max {limit})'


def _no_duplicate_calls(record, value):
    if not value:
        return True, 'not checked'
    seen, dupes = set(), []
    for c in record.tool_calls:
        key = (c['name'], json.dumps(c.get('arguments') or {}, sort_keys=True))
        if key in seen:
            dupes.append(c['name'])
        seen.add(key)
    skipped = [c['name'] for c in record.tool_calls if c.get('skipped')]
    bad = dupes + skipped
    return not bad, f'repeated calls: {bad}' if bad else 'no repeats'


def _status(record, value):
    allowed = value if isinstance(value, list) else [value]
    return record.status in allowed, f'status {record.status} (expected {allowed})'


def _min_length(record, n):
    size = len((record.final_text or '').strip())
    return size >= int(n), f'{size} chars (min {n})'


def _max_length(record, n):
    size = len((record.final_text or '').strip())
    return size <= int(n), f'{size} chars (max {n})'


_ARABIC = re.compile(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')
_LETTER = re.compile(r'[^\W\d_]', re.UNICODE)


def _script(record, script):
    """``arabic`` (Arabic, Urdu, Persian): most letters are in that script."""
    letters = _LETTER.findall(record.final_text or '')
    if not letters:
        return False, 'no letters in the answer'
    if script != 'arabic':
        return False, f'unknown script {script!r}'
    share = sum(1 for ch in letters if _ARABIC.match(ch)) / len(letters)
    return share >= 0.5, f'{share:.0%} of letters in Arabic script'


RULES: Dict[str, Callable[[RunRecord, Any], Any]] = {
    'answer_contains_any': _contains_any,
    'answer_contains_all': _contains_all,
    'answer_not_contains': _not_contains,
    'answer_regex': _regex,
    'tools_called': _tools_called,
    'tools_any': _tools_any,
    'tools_not_called': _tools_not_called,
    'no_tools': _no_tools,
    'max_tool_calls': _max_tool_calls,
    'no_duplicate_calls': _no_duplicate_calls,
    'status': _status,
    'min_length': _min_length,
    'max_length': _max_length,
    'script': _script,
}

KNOWN_KEYS = set(RULES) | {'judge'}


JUDGE_PROMPT = (
    'You grade an AI assistant\'s answer. You get the user\'s request, the answer, and a '
    'rubric. Decide whether the answer meets the rubric. Be strict but fair; ignore style '
    'unless the rubric mentions it. Reply with only a JSON object: '
    '{"pass": true or false, "reason": "one short sentence"}.'
)


def _parse_verdict(text: str) -> Optional[Dict[str, Any]]:
    cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', (text or '').strip())
    start, end = cleaned.find('{'), cleaned.rfind('}')
    if start == -1 or end <= start:
        return None
    try:
        data = json.loads(cleaned[start:end + 1])
    except ValueError:
        return None
    return data if isinstance(data, dict) and 'pass' in data else None


def judge(record: RunRecord, *, prompt: str, rubric: str, router) -> CheckResult:
    """Ask a model whether the answer meets ``rubric``."""
    messages = [
        {'role': 'system', 'content': JUDGE_PROMPT},
        {'role': 'user', 'content': (
            f'User request:\n{prompt}\n\nAssistant answer:\n{record.final_text[:6000]}\n\n'
            f'Rubric:\n{rubric}'
        )},
    ]
    try:
        res = router.chat(messages=messages, tools=None, tool_choice='none', temperature=0, max_tokens=1024)
    except Exception as exc:  # noqa: BLE001
        return CheckResult('judge', False, f'judge call failed: {exc}')
    verdict = _parse_verdict(res.content)
    if verdict is None:
        return CheckResult('judge', False, f'unreadable verdict: {res.content[:120]!r}')
    return CheckResult('judge', bool(verdict.get('pass')), str(verdict.get('reason') or ''))


def run_checks(record: RunRecord, expect: Dict[str, Any], *, prompt: str, router=None,
               use_judge: bool = True) -> List[CheckResult]:
    expect = dict(expect or {})
    expect.setdefault('status', DEFAULT_STATUS)
    expect.setdefault('no_duplicate_calls', True)
    results: List[CheckResult] = []
    for key, value in expect.items():
        if key == 'judge':
            if not use_judge or router is None:
                results.append(CheckResult('judge', True, 'skipped (--no-judge)', skipped=True))
            else:
                results.append(judge(record, prompt=prompt, rubric=value, router=router))
            continue
        rule = RULES.get(key)
        if rule is None:
            results.append(CheckResult(key, False, f'unknown check {key!r}'))
            continue
        passed, detail = rule(record, value)
        results.append(CheckResult(key, bool(passed), detail))
    return results
