from unittest import mock

import pytest
from django.core.mail import EmailMultiAlternatives, send_mail

from core.email_backends import RESEND_API_URL, ResendEmailBackend


def _ok():
    return mock.Mock(status_code=200, text='{"id":"abc"}')


@pytest.fixture
def backend_settings(settings):
    settings.EMAIL_BACKEND = 'core.email_backends.ResendEmailBackend'
    settings.RESEND_API_KEY = 're_test'
    settings.DEFAULT_FROM_EMAIL = 'noreply@example.com'
    return settings


def test_send_mail_posts_html_and_text_to_resend(backend_settings):
    with mock.patch('requests.Session.post', return_value=_ok()) as post:
        n = send_mail('Hi', 'plain body', None, ['a@example.com'], html_message='<b>hi</b>')
    assert n == 1
    url = post.call_args.args[0]
    payload = post.call_args.kwargs['json']
    assert url == RESEND_API_URL
    assert payload == {
        'from': 'noreply@example.com', 'to': ['a@example.com'], 'subject': 'Hi',
        'text': 'plain body', 'html': '<b>hi</b>',
    }


def test_empty_text_body_is_omitted_when_html_present(backend_settings):
    with mock.patch('requests.Session.post', return_value=_ok()) as post:
        send_mail('Hi', '', None, ['a@example.com'], html_message='<b>hi</b>')
    payload = post.call_args.kwargs['json']
    assert 'text' not in payload and payload['html'] == '<b>hi</b>'


def test_auth_header_and_attachments(backend_settings):
    msg = EmailMultiAlternatives('S', 'body', 'from@example.com', ['to@example.com'],
                                 cc=['c@example.com'], reply_to=['r@example.com'])
    msg.attach('note.txt', 'hello', 'text/plain')
    with mock.patch('requests.Session.post', return_value=_ok()) as post:
        assert ResendEmailBackend().send_messages([msg]) == 1
    payload = post.call_args.kwargs['json']
    assert payload['cc'] == ['c@example.com'] and payload['reply_to'] == ['r@example.com']
    assert payload['attachments'] == [{'filename': 'note.txt', 'content': 'aGVsbG8=', 'content_type': 'text/plain'}]


def test_api_error_raises_unless_fail_silently(backend_settings):
    bad = mock.Mock(status_code=403, text='{"message":"domain not verified"}')
    with mock.patch('requests.Session.post', return_value=bad):
        with pytest.raises(RuntimeError, match='403'):
            send_mail('Hi', 'x', None, ['a@example.com'])
        assert send_mail('Hi', 'x', None, ['a@example.com'], fail_silently=True) == 0
