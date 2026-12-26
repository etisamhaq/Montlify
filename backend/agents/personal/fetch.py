"""Fetch a user-supplied web page without letting it reach internal services.

A URL typed by a user (or chosen by an agent) must not make the server call
its own network (``http://169.254.169.254/``, ``http://localhost:5432``...).
So: http(s) only, standard ports only, every address the host resolves to
must be public, redirects are followed by hand and re-checked, and the body
is capped.
"""

from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx

MAX_BYTES = 3 * 1024 * 1024
MAX_REDIRECTS = 4
TIMEOUT = 12.0
USER_AGENT = 'MontlifyBot/1.0 (+https://montlify.com; fetches pages users add to My Files)'


class FetchError(ValueError):
    """The page can't be fetched; the message is safe to show the user."""


@dataclass
class FetchedPage:
    url: str
    content_type: str
    body: bytes


def _check_host(host: str, port: int) -> None:
    if not host:
        raise FetchError('That URL has no host.')
    if port not in (80, 443):
        raise FetchError('Only standard web ports (80 and 443) are allowed.')
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise FetchError(f'Could not find the site {host}.')
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global or ip.is_multicast:
            raise FetchError('That address is not a public website.')


def check_url(url: str) -> str:
    parsed = urlparse((url or '').strip())
    if parsed.scheme not in ('http', 'https'):
        raise FetchError('Only http and https links can be added.')
    if parsed.username or parsed.password:
        raise FetchError('Links with a username or password are not allowed.')
    port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    _check_host(parsed.hostname or '', port)
    return parsed.geturl()


def fetch(url: str, *, client: Optional[httpx.Client] = None) -> FetchedPage:
    own = client is None
    client = client or httpx.Client(timeout=TIMEOUT, follow_redirects=False,
                                    headers={'User-Agent': USER_AGENT})
    try:
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            current = check_url(current)
            with client.stream('GET', current) as res:
                if res.is_redirect:
                    location = res.headers.get('location')
                    if not location:
                        raise FetchError('The site sent a redirect without a target.')
                    current = urljoin(current, location)
                    continue
                if res.status_code >= 400:
                    raise FetchError(f'The site answered with HTTP {res.status_code}.')
                body = bytearray()
                for chunk in res.iter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_BYTES:
                        raise FetchError('That page is too large (over 3 MB).')
                return FetchedPage(url=current, content_type=res.headers.get('content-type', ''),
                                   body=bytes(body))
        raise FetchError('Too many redirects.')
    except httpx.HTTPError as exc:
        raise FetchError(f'Could not fetch the page: {exc.__class__.__name__}.')
    finally:
        if own:
            client.close()
