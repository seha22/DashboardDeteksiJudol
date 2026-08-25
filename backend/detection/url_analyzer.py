"""
URL string analyzer — no HTTP requests, pure string analysis.

Parses the URL structure and applies detection rules to:
- Domain tokens
- Path tokens
- Query parameter keys and values
"""

from __future__ import annotations
import re
from urllib.parse import urlparse, parse_qs

from detection.keywords import JUDOL_KEYWORDS, HOAKS_KEYWORDS
from detection.patterns import PATTERNS

Signal = dict


_ALL_KW = JUDOL_KEYWORDS + HOAKS_KEYWORDS

# Domain tokens strongly associated with gambling
_JUDOL_DOMAIN_TOKENS = {
    "slot", "togel", "casino", "poker", "bet", "judi",
    "gaming", "spin", "jackpot", "sabung", "dingdong",
}


def analyze_url_string(url: str) -> list[Signal]:
    """Analyze URL purely as a string — no network calls."""
    signals: list[Signal] = []
    url_lower = url.lower()

    try:
        parsed = urlparse(url_lower)
        domain = parsed.netloc or ""
        path = parsed.path or ""
        query = parsed.query or ""
    except Exception:
        return signals

    # 1. Check domain tokens
    domain_parts = re.split(r"[.\-_/]", domain)
    for token in domain_parts:
        if token in _JUDOL_DOMAIN_TOKENS:
            signals.append({
                "rule_name": "url:domain_judol_token",
                "matched_text": token,
                "weight": 35,
                "category": "judol",
                "sub_category": "judol:domain",
            })

    # 2. Check path tokens
    path_tokens = re.split(r"[/\-_?&=]", path)
    for token in path_tokens:
        if token in _JUDOL_DOMAIN_TOKENS:
            signals.append({
                "rule_name": "url:path_judol_token",
                "matched_text": token,
                "weight": 20,
                "category": "judol",
                "sub_category": "judol:domain",
            })

    # 3. Run regex patterns against full URL string
    for pattern in PATTERNS:
        if pattern.regex.search(url):
            signals.append({
                "rule_name": f"url_pattern:{pattern.name}",
                "matched_text": url[:80],
                "weight": pattern.weight,
                "category": pattern.category,
                "sub_category": pattern.sub_category,
            })

    # 4. Keyword match against the full URL string
    for entry in _ALL_KW:
        kw = entry["keyword"].lower().replace(" ", "")  # collapse spaces for URL matching
        if kw in url_lower.replace("-", "").replace("_", ""):
            signals.append({
                "rule_name": f"url_keyword:{kw}",
                "matched_text": kw,
                "weight": entry["weight"],
                "category": entry["category"],
                "sub_category": entry.get("sub_category", ""),
            })

    # Deduplicate by rule_name
    seen: set[str] = set()
    deduped: list[Signal] = []
    for s in signals:
        if s["rule_name"] not in seen:
            seen.add(s["rule_name"])
            deduped.append(s)

    return deduped
