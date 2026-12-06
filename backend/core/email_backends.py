"""Django email backend that sends through Resend's HTTP API.

HTTP instead of SMTP because Render's free tier blocks outbound SMTP ports.
Enabled when ``RESEND_API_KEY`` is set (see settings.py).
"""
import base64
import logging
import mimetypes

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

RESEND_API_URL = 'https://api.resend.com/emails'


class ResendEmailBackend(BaseEmailBackend):
    def __init__(self, api_key=None, timeout=None, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.api_key = api_key or getattr(settings, 'RESEND_API_KEY', '')
        self.timeout = timeout or getattr(settings, 'EMAIL_TIMEOUT', None) or 10

    def send_messages(self, email_messages):
        if not email_messages:
            return 0
        sent = 0
        with requests.Session() as session:
            session.headers.update({
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json',
            })
            for message in email_messages:
                try:
                    if self._send(session, message):
                        sent += 1
                except Exception:
                    if not self.fail_silently:
                        raise
                    logger.exception('Resend: failed to send email')
        return sent

    def _send(self, session, message):
        if not message.recipients():
            return False
        resp = session.post(RESEND_API_URL, json=self._payload(message), timeout=self.timeout)
        if resp.status_code >= 400:
            raise RuntimeError(f'Resend API error {resp.status_code}: {resp.text[:500]}')
        return True

    @staticmethod
    def _payload(message):
        payload = {
            'from': message.from_email or settings.DEFAULT_FROM_EMAIL,
            'to': list(message.to),
            'subject': message.subject,
        }
        if message.cc:
            payload['cc'] = list(message.cc)
        if message.bcc:
            payload['bcc'] = list(message.bcc)
        if message.reply_to:
            payload['reply_to'] = list(message.reply_to)

        html = None
        if getattr(message, 'content_subtype', 'plain') == 'html':
            html = message.body
        else:
            for content, mimetype in getattr(message, 'alternatives', []) or []:
                if mimetype == 'text/html':
                    html = content
                    break
            if message.body:
                payload['text'] = message.body
        if html:
            payload['html'] = html
        if 'text' not in payload and 'html' not in payload:
            payload['text'] = ''

        attachments = []
        for att in message.attachments:
            if isinstance(att, tuple):
                filename, content, mimetype = att
            else:  # MIMEBase
                filename = att.get_filename() or 'attachment'
                content = att.get_payload(decode=True) or b''
                mimetype = att.get_content_type()
            if isinstance(content, str):
                content = content.encode()
            item = {'filename': filename, 'content': base64.b64encode(content).decode()}
            ctype = mimetype or mimetypes.guess_type(filename or '')[0]
            if ctype:
                item['content_type'] = ctype
            attachments.append(item)
        if attachments:
            payload['attachments'] = attachments
        return payload
