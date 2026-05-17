#!/usr/bin/env python3
"""Side-by-side comparison of manual / replay / agent eval runs.

The consistency promise: all three Inspect AI Tasks share the same
golden dataset and the same scorers. Only the Solver changes:

    manual  → return_captured_output()       (human triggered /plan in Windsurf)
    replay  → windsurf_full_replay_solver()  (planner+implementor prompts re-run in Inspect AI)
    agent   → sdd_agent_solver()             (autonomous agent in Docker sandbox)

This script reads the latest log file from each mode's log directory, lines
them up by (sample_id, scorer_name), and prints:

  1. A per-sample table showing each mode's score (and the deltas vs manual).
  2. A per-scorer average table.
  3. A "promotion verdict" answering: does the agent match or beat the manual
     baseline on every scorer? If yes, you have the data to promote this
     ticket class from manual-Windsurf to agent-driven.

Usage:
    python3 compare_modes.py \\
        --manual ./logs/manual \\
        --replay ./logs/replay \\
        --agent  ./logs/agent

Any of --manual / --replay / --agent may be omitted; the script just shows
the modes you provide.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ScoresByScorer = dict[str, float]
ScoresBySample = dict[str, ScoresByScorer]
ModeScores = dict[str, ScoresBySample]  # mode_label -> {sample_id -> {scorer -> value}}


def _latest_log(log_dir: Path) -> Path:
    if not log_dir.exists():
        raise SystemExit(f"Log dir does not exist: {log_dir}")
    candidates = sorted(log_dir.glob("*.eval.json")) + sorted(log_dir.glob("*.json"))
    if not candidates:
        raise SystemExit(f"No *.json eval logs found in {log_dir}")
    return candidates[-1]


def _extract(log_path: Path) -> ScoresBySample:
    payload = json.loads(log_path.read_text())
    samples = payload.get("samples") or payload.get("eval", {}).get("samples", [])
    out: ScoresBySample = {}
    for s in samples:
        sid = str(s.get("id") or s.get("sample_id") or "unknown")
        raw = s.get("scores") or {}
        out[sid] = {
            scorer: (
                float(v.get("value", 0.0))
                if isinstance(v, dict)
                else float(v)
            )
            for scorer, v in raw.items()
        }
    return out


def _all_scorers(modes: ModeScores) -> list[str]:
    found: set[str] = set()
    for mode in modes.values():
        for sample in mode.values():
            found.update(sample.keys())
    return sorted(found)


def _all_samples(modes: ModeScores) -> list[str]:
    found: set[str] = set()
    for mode in modes.values():
        found.update(mode.keys())
    return sorted(found)


def _print_per_sample(modes: ModeScores) -> None:
    scorers = _all_scorers(modes)
    samples = _all_samples(modes)
    mode_labels = list(modes.keys())

    print("\n" + "=" * 100)
    print("PER-SAMPLE SCORES (per scorer, all modes side-by-side)")
    print("=" * 100)
    header = f"{'Sample':<14} {'Scorer':<22} " + " ".join(
        f"{m:>10}" for m in mode_labels
    )
    if "manual" in modes and len(mode_labels) > 1:
        header += "    Δ vs manual"
    print(header)
    print("-" * len(header))

    for sid in samples:
        for scorer in scorers:
            cells = []
            for mode in mode_labels:
                val = modes[mode].get(sid, {}).get(scorer)
                cells.append(f"{val:>10.3f}" if val is not None else f"{'-':>10}")
            row = f"{sid:<14} {scorer:<22} " + " ".join(cells)
            if "manual" in modes and len(mode_labels) > 1:
                manual_val = modes["manual"].get(sid, {}).get(scorer)
                for mode in mode_labels:
                    if mode == "manual":
                        continue
                    other = modes[mode].get(sid, {}).get(scorer)
                    if manual_val is not None and other is not None:
                        delta = other - manual_val
                        marker = "↑" if delta > 0.001 else ("↓" if delta < -0.001 else "=")
                        row += f"  {mode}:{delta:+.3f}{marker}"
            print(row)


def _print_per_scorer_averages(modes: ModeScores) -> dict[str, dict[str, float]]:
    scorers = _all_scorers(modes)
    print("\n" + "=" * 80)
    print("PER-SCORER AVERAGES (across all samples)")
    print("=" * 80)
    mode_labels = list(modes.keys())
    header = f"{'Scorer':<24} " + " ".join(f"{m:>12}" for m in mode_labels)
    print(header)
    print("-" * len(header))

    averages: dict[str, dict[str, float]] = {scorer: {} for scorer in scorers}
    for scorer in scorers:
        cells = []
        for mode in mode_labels:
            vals = [
                s.get(scorer)
                for s in modes[mode].values()
                if s.get(scorer) is not None
            ]
            if not vals:
                cells.append(f"{'-':>12}")
                continue
            avg = sum(vals) / len(vals)
            averages[scorer][mode] = avg
            cells.append(f"{avg:>12.3f}")
        print(f"{scorer:<24} " + " ".join(cells))
    return averages


def _print_promotion_verdict(averages: dict[str, dict[str, float]]) -> int:
    if "manual" not in {m for s in averages.values() for m in s} or "agent" not in {
        m for s in averages.values() for m in s
    }:
        print("\n(Skipping promotion verdict — need both manual and agent modes.)")
        return 0

    print("\n" + "=" * 80)
    print("PROMOTION VERDICT — does agent match or beat manual on every scorer?")
    print("=" * 80)
    fails = 0
    for scorer in sorted(averages):
        manual = averages[scorer].get("manual")
        agent = averages[scorer].get("agent")
        if manual is None or agent is None:
            print(f"{scorer:<24} insufficient data ({manual=}, {agent=})")
            continue
        delta = agent - manual
        passes = delta >= -0.01  # small tolerance
        verdict = "PASS ✅" if passes else "FAIL ❌"
        print(
            f"{scorer:<24} manual={manual:.3f}  agent={agent:.3f}  Δ={delta:+.3f}  {verdict}"
        )
        if not passes:
            fails += 1
    print()
    if fails == 0:
        print("✅ Agent matches or exceeds manual on every scorer. Safe to promote.")
    else:
        print(f"❌ Agent regressed on {fails} scorer(s). Do NOT promote yet.")
    return fails


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manual", type=Path, help="Inspect AI log dir for Stage A (manual captures)")
    parser.add_argument("--replay", type=Path, help="Inspect AI log dir for Stage B (replay)")
    parser.add_argument("--agent", type=Path, help="Inspect AI log dir for Stage C (autonomous agent)")
    args = parser.parse_args()

    modes: ModeScores = {}
    for label, log_dir in [("manual", args.manual), ("replay", args.replay), ("agent", args.agent)]:
        if log_dir is not None:
            modes[label] = _extract(_latest_log(log_dir))

    if not modes:
        parser.error("Provide at least one of --manual / --replay / --agent")

    _print_per_sample(modes)
    averages = _print_per_scorer_averages(modes)
    fails = _print_promotion_verdict(averages)
    return 1 if fails > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
