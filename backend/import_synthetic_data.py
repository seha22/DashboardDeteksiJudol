"""
Import synthetic labelled samples into the dashboard database.

For each sample:
  1. Run it through the detection engine (same pipeline as the API)
  2. Save the result to scan_results table
  3. Compare engine classification against ground-truth label
  4. Print an accuracy report

Run:
    python import_synthetic_data.py
    python import_synthetic_data.py --file data/labelled/synthetic_samples.json
    python import_synthetic_data.py --dry-run --verbose
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

from database import create_db_and_tables, engine
from detection.engine import run_detection
from models.scan import ScanResult
from models.user import User
from utils.sanitize import sanitize_input
from sqlmodel import Session, select

# ── Config ─────────────────────────────────────────────────────────────────────
DEFAULT_FILE = os.path.join(
    os.path.dirname(__file__), "data", "labelled", "synthetic_samples.json"
)

# Import attributed to this non-login system user
SYSTEM_USERNAME = "system_importer"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_or_create_system_user(session: Session) -> int:
    user = session.exec(select(User).where(User.username == SYSTEM_USERNAME)).first()
    if user:
        return user.id
    from auth.utils import hash_password
    user = User(
        username=SYSTEM_USERNAME,
        hashed_password=hash_password("system-not-for-login"),
        role="operator",
        is_active=False,  # disabled — cannot log in
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user.id


def _label_match(ground_truth: str, engine_result: str) -> bool:
    """
    Flexible match rules:
    - Exact match always correct.
    - ground_truth 'mixed' is correct if engine says judol, hoaks, or mixed
      (mixed is inherently ambiguous; any signal detection is acceptable).
    """
    if ground_truth == engine_result:
        return True
    if ground_truth == "mixed" and engine_result in ("judol", "hoaks", "mixed"):
        return True
    return False


# ── Core import ───────────────────────────────────────────────────────────────

def import_samples(
    filepath: str,
    dry_run: bool = False,
    verbose: bool = False,
) -> None:
    print(f"\nLoading: {filepath}")
    with open(filepath, encoding="utf-8") as f:
        samples = json.load(f)
    print(f"  {len(samples)} samples loaded.\n")

    create_db_and_tables()

    results: list[dict] = []
    confusion: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    with Session(engine) as session:
        system_user_id = _get_or_create_system_user(session)
        if not dry_run:
            print(f"  System user: id={system_user_id} ({SYSTEM_USERNAME})\n")

        for sample in samples:
            raw_input: str    = sample["text"]
            input_type: str   = sample.get("source_type", "text")
            ground_truth: str = sample["label"]
            sample_id: int    = sample["id"]
            ts_str: str       = sample.get("timestamp", datetime.utcnow().isoformat())

            clean_input = sanitize_input(raw_input)

            # Same detection pipeline as POST /scan
            detection   = run_detection(
                raw_input=clean_input,
                input_type=input_type,
                fetch_confirmed=False,
            )

            engine_label = detection["classification"]
            risk_score   = detection["risk_score"]
            signals      = detection["signals"]
            matched      = _label_match(ground_truth, engine_label)

            results.append({
                "sample_id":    sample_id,
                "ground_truth": ground_truth,
                "engine_label": engine_label,
                "risk_score":   risk_score,
                "signal_count": len(signals),
                "match":        matched,
            })
            confusion[ground_truth][engine_label] += 1

            if verbose:
                status = "OK " if matched else "ERR"
                print(
                    f"  [{status}] #{sample_id:3d}  "
                    f"truth={ground_truth:<6s}  "
                    f"engine={engine_label:<6s}  "
                    f"score={risk_score:3d}  "
                    f"signals={len(signals)}"
                )

            if not dry_run:
                record = ScanResult(
                    input_type=input_type,
                    raw_input=clean_input[:5000],
                    classification=engine_label,
                    risk_score=risk_score,
                    signals=json.dumps(signals),
                    scan_mode="string_only",
                    scanned_by=system_user_id,
                    created_at=datetime.fromisoformat(ts_str),
                )
                session.add(record)

        if not dry_run:
            session.commit()
            print(f"\n  {len(results)} records committed to scan_results.\n")

    _print_report(results, confusion, dry_run)


# ── Report printer ────────────────────────────────────────────────────────────

def _print_report(
    results: list[dict],
    confusion: dict[str, dict[str, int]],
    dry_run: bool,
) -> None:
    total   = len(results)
    correct = sum(1 for r in results if r["match"])
    accuracy = correct / total * 100 if total else 0.0

    sep = "=" * 62
    print(sep)
    print("  ACCURACY REPORT")
    print(sep)
    print(f"  Total samples  : {total}")
    print(f"  Correct        : {correct}")
    print(f"  Wrong          : {total - correct}")
    print(f"  Overall acc.   : {accuracy:.1f}%")
    print()

    # Per-label breakdown
    labels = sorted({r["ground_truth"] for r in results})
    print(f"  {'Label':<10} {'Total':>6} {'Correct':>8} {'Acc':>7}")
    print(f"  {'-'*10} {'-'*6} {'-'*8} {'-'*7}")
    for label in labels:
        sub = [r for r in results if r["ground_truth"] == label]
        n   = len(sub)
        c   = sum(1 for r in sub if r["match"])
        pct = c / n * 100 if n else 0.0
        bar = "#" * int(pct / 5)
        print(f"  {label:<10} {n:>6} {c:>8} {pct:>6.1f}%  {bar}")

    # Confusion matrix
    all_labels = sorted(
        {k for k in confusion}
        | {k for v in confusion.values() for k in v}
    )
    print()
    print("  CONFUSION MATRIX  (row=ground_truth  col=engine_prediction)")
    header = f"  {'':14s}" + "".join(f"{l:>8s}" for l in all_labels)
    print(header)
    print(f"  {'-' * (14 + 8 * len(all_labels))}")
    for true_lbl in all_labels:
        row = f"  {true_lbl:<14s}"
        for pred_lbl in all_labels:
            n = confusion[true_lbl].get(pred_lbl, 0)
            row += f"{n:>8d}"
        print(row)

    print()
    if dry_run:
        print("  [DRY RUN] Nothing written to database.")
    else:
        print("  Records visible at:")
        print("    http://localhost:5173/reports")
        print("    http://localhost:5173/ (Dashboard charts)")
    print(sep)


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import synthetic samples into the dashboard database"
    )
    parser.add_argument(
        "--file", default=DEFAULT_FILE,
        help=f"Path to synthetic_samples.json (default: data/labelled/synthetic_samples.json)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Run detection + print report WITHOUT writing to database",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Print one line per sample",
    )
    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"ERROR: File tidak ditemukan: {args.file}")
        sys.exit(1)

    import_samples(filepath=args.file, dry_run=args.dry_run, verbose=args.verbose)


if __name__ == "__main__":
    main()
