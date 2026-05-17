#!/usr/bin/env python3
"""Compare an Inspect AI eval log directory against a committed baseline.

Inspect AI writes one *.eval (JSON) file per task run under --log-dir.
This script reads the most recent log, extracts per-sample scores per scorer,
and compares to a baseline JSON. Exits non-zero on any regression so CI can
fail the build.

Usage:
    python3 compare_to_baseline.py ./logs ./baselines/current.json
    python3 compare_to_baseline.py ./logs ./baselines/current.json --promote

The --promote flag overwrites the baseline with the new run (only do this
when you've verified the improvement is intentional).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def _latest_eval_log(log_dir: Path) -> Path:
    candidates = sorted(log_dir.glob("*.eval.json")) + sorted(log_dir.glob("*.json"))
    if not candidates:
        raise SystemExit(f"No eval log files found in {log_dir}")
    return candidates[-1]


def _extract_scores(log_path: Path) -> dict[str, dict[str, float]]:
    """Returns {sample_id: {scorer_name: score_value}}."""
    payload = json.loads(log_path.read_text())
    samples = payload.get("samples", []) or payload.get("eval", {}).get("samples", [])
    if not samples:
        raise SystemExit(f"Could not find samples in {log_path}")

    out: dict[str, dict[str, float]] = {}
    for s in samples:
        sid = str(s.get("id") or s.get("sample_id") or "unknown")
        scores = s.get("scores") or {}
        out[sid] = {
            scorer: float(score.get("value", 0.0)) if isinstance(score, dict) else float(score)
            for scorer, score in scores.items()
        }
    return out


def _print_table(
    current: dict[str, dict[str, float]],
    baseline: dict[str, dict[str, float]],
) -> int:
    all_scorers = sorted({s for v in current.values() for s in v})
    regressions = 0

    header = f"{'Sample':<18} " + " ".join(f"{s[:14]:>16}" for s in all_scorers)
    print(header)
    print("-" * len(header))

    for sid in sorted(current):
        cur = current[sid]
        base = baseline.get(sid, {})
        cells = []
        for scorer_name in all_scorers:
            c = cur.get(scorer_name)
            b = base.get(scorer_name)
            if c is None:
                cells.append(f"{'-':>16}")
                continue
            if b is None:
                cells.append(f"{c:>10.3f}  NEW")
                continue
            delta = c - b
            marker = "↑" if delta > 0.001 else ("↓" if delta < -0.001 else "=")
            if delta < -0.001:
                regressions += 1
            cells.append(f"{c:>6.3f} ({delta:+.3f}){marker}")
        print(f"{sid:<18} " + " ".join(cells))
    return regressions


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("log_dir", type=Path, help="Inspect AI --log-dir output")
    parser.add_argument("baseline", type=Path, help="baselines/current.json")
    parser.add_argument(
        "--promote",
        action="store_true",
        help="Overwrite baseline with the current run after comparison.",
    )
    parser.add_argument(
        "--fail-on-regression",
        action="store_true",
        default=True,
        help="Exit non-zero if any sample/scorer regressed.",
    )
    args = parser.parse_args()

    current = _extract_scores(_latest_eval_log(args.log_dir))
    baseline: dict[str, dict[str, float]] = (
        json.loads(args.baseline.read_text()) if args.baseline.exists() else {}
    )

    print(f"\nComparing {args.log_dir} → {args.baseline}\n")
    regressions = _print_table(current, baseline)

    if regressions:
        print(f"\n❌ {regressions} regression(s) detected.")
        if args.fail_on_regression and not args.promote:
            return 1
    else:
        print("\n✅ No regressions.")

    if args.promote:
        args.baseline.parent.mkdir(parents=True, exist_ok=True)
        args.baseline.write_text(json.dumps(current, indent=2, sort_keys=True))
        print(f"\nBaseline promoted to {args.baseline}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
