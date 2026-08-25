"""
Individual detection rule functions.

Each function takes a lowercase text string and returns a list of signal dicts:
  { rule_name, matched_text, weight, category, sub_category }

Rules are composable — the engine calls them all and aggregates.
DB custom keywords are fetched per-call via get_db_keyword_rules().
"""

from __future__ import annotations

import re
from typing import Any, Optional

from sqlmodel import Session, select

from detection.keywords import HOAKS_KEYWORDS, JUDOL_KEYWORDS
from detection.patterns import PATTERNS


Signal = dict[str, Any]


def _compile_keyword_patterns(keyword_list: list[dict]) -> list[tuple[dict, re.Pattern]]:
    """
    Pre-compile a word-boundary regex for each keyword entry.
    Compiled once at module load — not per detection call.
    Multi-word phrases like "slot gacor" use \\b on outer boundaries only.
    """
    compiled = []
    for entry in keyword_list:
        kw = entry["keyword"].lower()
        pattern = re.compile(r"\b" + re.escape(kw) + r"\b", re.IGNORECASE)
        compiled.append((entry, pattern))
    return compiled


# Pre-compiled at module load — zero overhead per call
_JUDOL_COMPILED = _compile_keyword_patterns(JUDOL_KEYWORDS)
_HOAKS_COMPILED = _compile_keyword_patterns(HOAKS_KEYWORDS)


def rule_judol_keywords(text: str) -> list[Signal]:
    """Match judol keywords using word-boundary regex against lowercased text."""
    signals: list[Signal] = []
    for entry, pattern in _JUDOL_COMPILED:
        if pattern.search(text):
            kw = entry["keyword"].lower()
            signals.append(
                {
                    "rule_name": f"keyword_judol:{kw}",
                    "matched_text": kw,
                    "weight": entry["weight"],
                    "category": "judol",
                    "sub_category": entry.get("sub_category", ""),
                }
            )
    return signals


def rule_hoaks_keywords(text: str) -> list[Signal]:
    """Match hoaks keywords using word-boundary regex against lowercased text."""
    signals: list[Signal] = []
    for entry, pattern in _HOAKS_COMPILED:
        if pattern.search(text):
            kw = entry["keyword"].lower()
            signals.append(
                {
                    "rule_name": f"keyword_hoaks:{kw}",
                    "matched_text": kw,
                    "weight": entry["weight"],
                    "category": "hoaks",
                    "sub_category": entry.get("sub_category", ""),
                }
            )
    return signals


def rule_regex_patterns(text: str) -> list[Signal]:
    """Run all compiled regex patterns and collect unique matches."""
    signals: list[Signal] = []
    for pattern in PATTERNS:
        matches = pattern.regex.findall(text)
        if matches:
            # Deduplicate match strings — only report once per pattern
            first_match = matches[0]
            matched_str = first_match if isinstance(first_match, str) else " ".join(first_match)
            signals.append(
                {
                    "rule_name": f"pattern:{pattern.name}",
                    "matched_text": matched_str[:120],   # cap length
                    "weight": pattern.weight,
                    "category": pattern.category,
                    "sub_category": pattern.sub_category,
                }
            )
    return signals


def get_db_keyword_rules(session: Session) -> list[Signal]:
    """
    Fetch active custom keywords from DB and match against... (called per detection run).
    Returns a *factory*: a callable(text) -> list[Signal].
    """
    from models.keyword import CustomKeyword  # local import to avoid circular
    records = session.exec(
        select(CustomKeyword).where(CustomKeyword.is_active == True)  # noqa: E712
    ).all()

    compiled = _compile_keyword_patterns([
        {
            "keyword": r.keyword,
            "weight": r.weight,
            "category": r.category,
            "sub_category": r.sub_category,
        }
        for r in records
    ])

    def _run(text: str) -> list[Signal]:
        signals: list[Signal] = []
        for entry, pattern in compiled:
            if pattern.search(text):
                kw = entry["keyword"].lower()
                signals.append({
                    "rule_name": f"keyword_{entry['category']}_custom:{kw}",
                    "matched_text": kw,
                    "weight": entry["weight"],
                    "category": entry["category"],
                    "sub_category": entry.get("sub_category", ""),
                })
        return signals

    return _run


ALL_RULES = [
    rule_judol_keywords,
    rule_hoaks_keywords,
    rule_regex_patterns,
]
