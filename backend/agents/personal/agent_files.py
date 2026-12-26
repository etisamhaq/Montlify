"""Export an agent to YAML and import one back (Phase 2, step 11).

The file holds only the agent's settings (no conversations, memory or keys),
so it is safe to share: ``montlify-agent`` format, version 1.

    format: montlify-agent
    version: 1
    name: Study Buddy
    icon: "📚"
    description: Quizzes you and explains things simply.
    temperature: 0.6
    tools: [generate_flashcards, generate_quiz]
    suggested_prompts: ["Quiz me on photosynthesis"]
    system_prompt: |
      You are a patient study partner...

Importing creates a new private agent for the caller. Tools the server
doesn't have are dropped and reported, rather than failing the import.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

import yaml

from ..models import Agent
from ..registry import registry

FORMAT = 'montlify-agent'
VERSION = 1
MAX_BYTES = 64 * 1024


class AgentFileError(ValueError):
    """The file can't be imported; the message is safe to show the user."""


def export_yaml(agent: Agent) -> str:
    data = {
        'format': FORMAT,
        'version': VERSION,
        'name': agent.name,
        'icon': agent.icon or '',
        'description': agent.description or '',
        'temperature': float(agent.temperature),
        'tools': list(agent.allowed_tools or []),
        'suggested_prompts': list(agent.suggested_prompts or []),
        'system_prompt': agent.system_prompt or '',
    }
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)


def filename_for(agent: Agent) -> str:
    slug = re.sub(r'[^a-z0-9]+', '-', agent.name.lower()).strip('-') or 'agent'
    return f'{slug[:60]}.agent.yaml'


def parse(text: str) -> Tuple[Dict[str, Any], List[str]]:
    """Validate an agent file. Returns ``(fields for AgentSerializer, warnings)``."""
    if not text or not text.strip():
        raise AgentFileError('The file is empty.')
    if len(text.encode('utf-8')) > MAX_BYTES:
        raise AgentFileError('Agent files can be at most 64 KB.')
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise AgentFileError(f'Not valid YAML: {str(exc).splitlines()[0]}')
    if not isinstance(data, dict):
        raise AgentFileError('The file must be a YAML mapping with the agent settings.')
    if data.get('format') not in (None, FORMAT):
        raise AgentFileError(f"This is not a Montlify agent file (format: {data.get('format')!r}).")
    if int(data.get('version') or VERSION) > VERSION:
        raise AgentFileError('This agent file is from a newer version of Montlify.')

    def text_field(key, limit):
        value = data.get(key, '')
        if value is None:
            return ''
        if not isinstance(value, (str, int, float)):
            raise AgentFileError(f'`{key}` must be text.')
        return str(value).strip()[:limit]

    name = text_field('name', 120)
    if not name:
        raise AgentFileError('The agent needs a `name`.')

    try:
        temperature = float(data.get('temperature', 0.7))
    except (TypeError, ValueError):
        raise AgentFileError('`temperature` must be a number.')
    if not 0 <= temperature <= 2:
        raise AgentFileError('`temperature` must be between 0 and 2.')

    tools = data.get('tools', data.get('allowed_tools')) or []
    prompts = data.get('suggested_prompts') or []
    if not isinstance(tools, list) or not isinstance(prompts, list):
        raise AgentFileError('`tools` and `suggested_prompts` must be lists.')

    warnings: List[str] = []
    known = set(registry.names())
    kept = [str(t) for t in tools if str(t) in known]
    dropped = [str(t) for t in tools if str(t) not in known]
    if dropped:
        warnings.append(f"Skipped tools this server doesn't have: {', '.join(dropped[:10])}")
    if tools and not kept:
        warnings.append('None of its tools exist here, so the agent can use all tools.')

    return {
        'name': name,
        'icon': text_field('icon', 16) or '🤖',
        'description': text_field('description', 2000),
        'system_prompt': text_field('system_prompt', 20000),
        'temperature': temperature,
        'allowed_tools': kept,
        'suggested_prompts': [str(p)[:300] for p in prompts][:6],
    }, warnings
