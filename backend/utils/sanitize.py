"""
Input sanitizer — runs before any input enters the detection engine.

Rules:
1. Strip HTML tags (prevent HTML injection into engine)
2. Collapse excessive whitespace
3. Trim leading/trailing whitespace
4. Remove null bytes and control characters
"""

import re

_HTML_TAG = re.compile(r"<[^>]+>")
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MULTI_SPACE = re.compile(r"[ \t]{2,}")


def sanitize_input(text: str) -> str:
    """Return sanitized copy of text. Never raises — always returns a string."""
    if not isinstance(text, str):
        return ""
    # 1. Remove null bytes / control chars
    text = _CONTROL_CHARS.sub("", text)
    # 2. Strip HTML tags
    text = _HTML_TAG.sub(" ", text)
    # 3. Collapse multi-spaces (but preserve newlines for readability)
    text = _MULTI_SPACE.sub(" ", text)
    # 4. Trim
    return text.strip()
