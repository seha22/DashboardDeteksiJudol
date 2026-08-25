"""
Risk scorer: aggregates signals into a 0–100 score and a classification label.

Scoring strategy (transparent & auditable):
  1. Sum the weights of all triggered signals.
  2. Apply a soft cap: score = min(raw_sum, 100).
  3. Classify based on thresholds and dominant signal category.

Thresholds (can be tuned):
  0–19  → clean
  20–49 → low risk (but classified by dominant category)
  50–79 → medium risk
  80+   → high risk

Classification logic:
  - If judol signals dominate  → "judol"
  - If hoaks signals dominate  → "hoaks"
  - If both present and close  → "mixed"
  - If no signals              → "clean"
"""

from __future__ import annotations
from typing import Any


Signal = dict[str, Any]


def compute_score_and_classification(signals: list[Signal]) -> tuple[int, str]:
    if not signals:
        return 0, "clean"

    raw_sum = sum(s["weight"] for s in signals)
    risk_score = min(raw_sum, 100)

    judol_weight = sum(s["weight"] for s in signals if s["category"] == "judol")
    hoaks_weight = sum(s["weight"] for s in signals if s["category"] == "hoaks")
    structural_weight = sum(s["weight"] for s in signals if s["category"] == "structural")

    # Structural signals amplify but don't classify alone
    effective_judol = judol_weight + (structural_weight // 2)
    effective_hoaks = hoaks_weight + (structural_weight // 2)

    if effective_judol == 0 and effective_hoaks == 0:
        # Only structural signals — low-confidence flag
        classification = "clean" if risk_score < 20 else "mixed"
    elif effective_judol > 0 and effective_hoaks > 0:
        # Both categories present — mixed only if both are significant
        gap = abs(effective_judol - effective_hoaks)
        if gap < 20:
            classification = "mixed"
        elif effective_judol > effective_hoaks:
            classification = "judol"
        else:
            classification = "hoaks"
    elif effective_judol > 0:
        classification = "judol"
    else:
        classification = "hoaks"

    return risk_score, classification
