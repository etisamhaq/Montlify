"""Tests for the agent tool registry."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from agents.registry import AgentTool, register_tool, registry


def test_register_and_lookup():
    @register_tool(
        name='echo',
        description='Echoes its input.',
        parameters={'type': 'object', 'properties': {'msg': {'type': 'string'}}, 'required': ['msg']},
        category='test',
    )
    def echo(msg: str) -> str:
        return msg

    tool = registry.get('echo')
    assert tool is not None
    assert tool.handler('hi') == 'hi'
    assert 'echo' in registry.names()


def test_to_openai_function_shape():
    @register_tool(
        name='sum2',
        description='Sum two numbers.',
        parameters={'type': 'object', 'properties': {'a': {'type': 'number'}, 'b': {'type': 'number'}}},
    )
    def _sum(a, b):
        return a + b

    schema = registry.get('sum2').to_openai_function()
    assert schema['type'] == 'function'
    assert schema['function']['name'] == 'sum2'
    assert 'parameters' in schema['function']


def test_filter_premium():
    registry.register(AgentTool(
        name='premium_only', description='', parameters={}, handler=lambda: None, is_premium=True,
    ))
    registry.register(AgentTool(
        name='free_one', description='', parameters={}, handler=lambda: None, is_premium=False,
    ))

    free_only = {t.name for t in registry.filter(allow_premium=False)}
    pro = {t.name for t in registry.filter(allow_premium=True)}

    assert 'premium_only' not in free_only
    assert 'free_one' in free_only
    assert {'premium_only', 'free_one'} <= pro


def test_unknown_lookup_returns_none():
    assert registry.get('does-not-exist') is None


@pytest.mark.parametrize(('name', 'required', 'options', 'defaults'), [
    (
        'generate_email',
        {'email_type': 'inquiry', 'recipient': 'landlord', 'subject_context': 'Broken heater'},
        {'key_points': 'Request a repair', 'tone': 'friendly', 'sender_name': 'Alice'},
        {'key_points': '', 'tone': 'formal', 'sender_name': ''},
    ),
    (
        'generate_social_media_posts',
        {'topic': 'Launch', 'platforms': ['linkedin', 'threads']},
        {'tone': 'professional', 'include_hashtags': False, 'include_emojis': False, 'num_variations': 3},
        {'tone': 'casual', 'include_hashtags': True, 'include_emojis': True, 'num_variations': 2},
    ),
])
def test_writing_tool(name, required, options, defaults):
    tool = registry.get(name)
    assert tool is not None
    assert tool.category == 'writing'
    assert tool.is_premium is False
    assert tool in registry.filter(allow_premium=False)

    schema = tool.parameters
    assert schema['type'] == 'object'
    assert set(schema['required']) == set(required)
    properties = schema['properties']
    arguments = {**required, **options}
    assert properties.keys() == arguments.keys()
    types = {str: 'string', list: 'array', bool: 'boolean', int: 'integer'}
    for key, value in arguments.items():
        assert properties[key]['type'] == types[type(value)]
    for key, value in defaults.items():
        assert properties[key]['default'] == value
    if 'platforms' in required:
        items = properties['platforms']['items']
        assert items['type'] == 'string'
        assert set(required['platforms']) <= set(items['enum'])

    with patch('tools.ai_service.AIService', autospec=True) as service:
        method = getattr(service.return_value, name)
        assert tool.handler(**required) is method.return_value
        method.assert_called_once_with(**required, **defaults)
        method.reset_mock()
        assert tool.handler(**required, **options) is method.return_value
        method.assert_called_once_with(**required, **options)


@pytest.mark.parametrize(('name', 'category', 'premium', 'required'), [
    ('build_resume', 'writing', True, ['full_name', 'target_role', 'experience']),
    ('optimize_linkedin_post', 'seo', False, ['content']),
    ('generate_itinerary', 'utility', False, ['destination', 'duration', 'budget']),
])
def test_generator_registration(name, category, premium, required):
    tool = registry.get(name)
    assert tool is not None
    assert tool.category == category
    assert tool.is_premium is premium

    schema = tool.to_openai_function()
    assert schema['type'] == 'function'
    function = schema['function']
    assert function['name'] == name
    assert function['description']
    parameters = function['parameters']
    assert parameters['type'] == 'object'
    assert set(parameters['required']) == set(required)
    assert set(required) <= parameters['properties'].keys()

    arguments = {key: 'example' for key in required}
    defaults = {
        key: prop['default'] for key, prop in parameters['properties'].items() if key not in required
    }
    with patch('tools.ai_service.AIService', autospec=True) as service:
        method = getattr(service.return_value, name)
        assert tool.handler(**arguments) is method.return_value
        method.assert_called_once_with(**arguments, **defaults)
