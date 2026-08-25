"""
URL fetcher — optional, only runs when fetch_confirmed=True.

Safety measures:
- Hard timeout: 8 seconds total
- Blocked IP ranges: localhost, private networks
- Domain blocklist: can be extended
- Only follows HTTP/HTTPS — no other protocols
- Response body truncated to 10 000 chars before analysis
"""

from __future__ import annotations
import ipaddress
import re
from urllib.parse import urlparse

import httpx

_BLOCKED_DOMAINS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
}

_PRIVATE_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
]

_MAX_BODY_CHARS = 10_000
_TIMEOUT_SECONDS = 8


class FetchError(Exception):
    pass


def _is_safe_url(url: str) -> None:
    """Raise FetchError if URL targets private/blocked resources."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise FetchError("Hanya HTTP/HTTPS yang diizinkan.")
    host = parsed.hostname or ""
    if not host:
        raise FetchError("URL tidak memiliki host yang valid.")
    if host in _BLOCKED_DOMAINS:
        raise FetchError(f"Host '{host}' diblokir.")
    # Try to resolve as IP
    try:
        addr = ipaddress.ip_address(host)
        for net in _PRIVATE_RANGES:
            if addr in net:
                raise FetchError(f"Akses ke IP privat ({host}) tidak diizinkan.")
    except ValueError:
        pass  # Not an IP address, ok


def fetch_url_content(url: str) -> str:
    """Fetch URL and return truncated body text. Raises FetchError on failure."""
    _is_safe_url(url)
    try:
        with httpx.Client(
            timeout=_TIMEOUT_SECONDS,
            follow_redirects=True,
            max_redirects=3,
            headers={"User-Agent": "JudolDetector/0.1 (prototype; synthetic-data-only)"},
        ) as client:
            resp = client.get(url)
            resp.raise_for_status()
            # Strip HTML tags naively for text analysis
            text = re.sub(r"<[^>]+>", " ", resp.text)
            return text[:_MAX_BODY_CHARS]
    except httpx.HTTPStatusError as exc:
        raise FetchError(f"HTTP error: {exc.response.status_code}") from exc
    except httpx.RequestError as exc:
        raise FetchError(f"Request gagal: {exc}") from exc
