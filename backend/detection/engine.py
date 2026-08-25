"""
Detection engine orchestrator.

Entry point: run_detection(raw_input, input_type, fetch_confirmed, session)
Returns a DetectionResult dict with: classification, risk_score, signals[]
"""

from __future__ import annotations
from typing import Any, Optional

from sqlmodel import Session

from detection.rules import ALL_RULES, get_db_keyword_rules
from detection.scorer import compute_score_and_classification
from detection.url_analyzer import analyze_url_string


def run_detection(
    raw_input: str,
    input_type: str,
    fetch_confirmed: bool = False,
    session: Optional[Session] = None,
) -> dict[str, Any]:
    """
    Orchestrate detection pipeline.

    URL mode:
      - Default: string-only analysis of the URL.
      - If fetch_confirmed=True: fetch body then run full text analysis.
    Text mode:
      - Run all keyword + regex rules on the text.

    If session is provided, active custom keywords from the DB are also applied.
    """
    text_to_analyze = raw_input.lower()
    signals: list[dict] = []

    # Build the effective rule list: hardcoded + optional DB rules
    active_rules = list(ALL_RULES)
    if session is not None:
        db_rule_fn = get_db_keyword_rules(session)
        active_rules.append(db_rule_fn)

    if input_type == "url":
        # Always run string analysis
        signals.extend(analyze_url_string(raw_input))

        if fetch_confirmed:
            # Attempt to fetch the URL body and run text rules on it
            try:
                from detection.url_fetcher import FetchError, fetch_url_content
                body = fetch_url_content(raw_input)
                body_lower = body.lower()
                for rule_fn in active_rules:
                    signals.extend(rule_fn(body_lower))
            except Exception as exc:
                # Fetch failure is non-fatal — record as a signal
                signals.append({
                    "rule_name": "url:fetch_failed",
                    "matched_text": str(exc)[:120],
                    "weight": 5,
                    "category": "structural",
                    "sub_category": "",
                })
    else:
        # Text mode — run all rules
        for rule_fn in active_rules:
            signals.extend(rule_fn(text_to_analyze))

    # Deduplicate by rule_name (last writer wins for now)
    seen: set[str] = set()
    deduped: list[dict] = []
    for s in signals:
        if s["rule_name"] not in seen:
            seen.add(s["rule_name"])
            deduped.append(s)

    risk_score, classification = compute_score_and_classification(deduped)

    return {
        "classification": classification,
        "risk_score": risk_score,
        "signals": deduped,
    }
