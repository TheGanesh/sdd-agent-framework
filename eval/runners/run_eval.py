#!/usr/bin/env python3
"""
SDD Agent Eval Runner
=====================

Iterates the golden dataset under eval/golden/, scores each story's matching
fixture from eval/fixtures/ across three dimensions (plan / code / review),
and emits a scorecard JSON to eval/baselines/.

Designed to be dependency-free (Python stdlib only) so it runs in any CI.
LLM-as-judge calls are stubbed by default; replace `call_llm_judge()` with
your provider of choice (Anthropic / OpenAI / Bedrock / etc.) in production.

Usage:
    python3 eval/runners/run_eval.py
    python3 eval/runners/run_eval.py --story COMM-101
    python3 eval/runners/run_eval.py --baseline eval/baselines/scorecard-XYZ.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "eval" / "golden"
FIXTURES = ROOT / "eval" / "fixtures"
BASELINES = ROOT / "eval" / "baselines"


# ---------- Patch parsing ----------------------------------------------------

DIFF_FILE_RE = re.compile(r"^\+\+\+ b/(.+)$", re.MULTILINE)


def files_in_patch(patch: str) -> list[str]:
    files = []
    for m in DIFF_FILE_RE.finditer(patch):
        path = m.group(1).strip()
        if path != "/dev/null":
            files.append(path)
    return files


def added_lines(patch: str) -> str:
    return "\n".join(
        line[1:] for line in patch.splitlines()
        if line.startswith("+") and not line.startswith("+++")
    )


# ---------- Scoring dataclasses ---------------------------------------------

@dataclass
class DimensionScore:
    name: str
    score_0_to_100: int
    findings: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class StoryScore:
    story_id: str
    type: str
    plan: DimensionScore
    code: DimensionScore
    review: DimensionScore
    weighted_total: float


# ---------- Deterministic plan scoring --------------------------------------

def score_plan(rubric: dict, agent_spec: str) -> DimensionScore:
    findings: list[str] = []
    cfg = rubric["plan_quality"]

    must_files = cfg.get("must_mention_files", [])
    files_found = [f for f in must_files if f in agent_spec]
    files_missing = [f for f in must_files if f not in agent_spec]
    if files_missing:
        findings.append(f"plan missing mention of files: {files_missing}")

    must_kw = cfg.get("must_mention_keywords", [])
    kw_found = [k for k in must_kw if k in agent_spec]
    kw_missing = [k for k in must_kw if k not in agent_spec]
    if kw_missing:
        findings.append(f"plan missing keywords: {kw_missing}")

    must_acs = cfg.get("must_cover_acs", [])
    ac_found = [a for a in must_acs if re.search(rf"\b{re.escape(a)}\b", agent_spec)]
    ac_missing = [a for a in must_acs if a not in ac_found]
    if ac_missing:
        findings.append(f"plan missing AC coverage: {ac_missing}")

    total = (len(must_files) + len(must_kw) + len(must_acs)) or 1
    hits = len(files_found) + len(kw_found) + len(ac_found)
    score = int(round(100 * hits / total))

    return DimensionScore(
        name="plan_quality",
        score_0_to_100=score,
        findings=findings,
        details={
            "files_hit": f"{len(files_found)}/{len(must_files)}",
            "keywords_hit": f"{len(kw_found)}/{len(must_kw)}",
            "acs_hit": f"{len(ac_found)}/{len(must_acs)}",
        },
    )


# ---------- Deterministic code scoring --------------------------------------

def score_code(rubric: dict, agent_diff: str) -> DimensionScore:
    findings: list[str] = []
    cfg = rubric["code_quality"]

    expected_files = set(cfg.get("expected_files_changed", []))
    actual_files = set(files_in_patch(agent_diff))
    missing_files = expected_files - actual_files
    extra_files = actual_files - expected_files
    if missing_files:
        findings.append(f"diff missing expected file changes: {sorted(missing_files)}")
    if extra_files:
        findings.append(f"scope creep — files modified outside spec: {sorted(extra_files)}")
    max_files = cfg.get("max_files_changed")
    if max_files is not None and len(actual_files) > max_files:
        findings.append(
            f"too many files changed: {len(actual_files)} > max {max_files}"
        )

    added = added_lines(agent_diff)
    must_have = cfg.get("must_contain_code", [])
    must_have_hits = [s for s in must_have if s in added]
    must_have_miss = [s for s in must_have if s not in added]
    if must_have_miss:
        findings.append(f"missing required code substrings: {must_have_miss}")

    must_not = cfg.get("must_not_contain_code", [])
    forbidden = [s for s in must_not if s in added]
    if forbidden:
        findings.append(f"forbidden substrings present: {forbidden}")

    test_methods = cfg.get("tests_must_include", [])
    tests_present = [t for t in test_methods if t in agent_diff]
    tests_missing = [t for t in test_methods if t not in agent_diff]
    if tests_missing:
        findings.append(f"required test methods missing: {tests_missing}")

    file_score = 100 * (1 - len(missing_files) / max(1, len(expected_files)))
    if extra_files:
        file_score -= 15 * len(extra_files)
    must_have_score = 100 * len(must_have_hits) / max(1, len(must_have))
    must_have_score -= 25 * len(forbidden)
    test_score = 100 * len(tests_present) / max(1, len(test_methods))

    score = int(round(max(0, min(100, 0.4 * file_score + 0.3 * must_have_score + 0.3 * test_score))))

    return DimensionScore(
        name="code_quality",
        score_0_to_100=score,
        findings=findings,
        details={
            "expected_files": f"{len(expected_files - missing_files)}/{len(expected_files)}",
            "extra_files": sorted(extra_files),
            "must_have_hits": f"{len(must_have_hits)}/{len(must_have)}",
            "tests_present": f"{len(tests_present)}/{len(test_methods)}",
            "forbidden_present": forbidden,
        },
    )


# ---------- Deterministic review-readiness scoring --------------------------

CPNI_RISKY = [
    re.compile(r"log.*\bgetName\(\)"),
    re.compile(r"log.*\bgetEmail\(\)"),
    re.compile(r"log.*\bgetAddress\(\)"),
    re.compile(r'"message".*getName\(\)'),
    re.compile(r'"message".*getEmail\(\)'),
]
PCI_RISKY = [
    re.compile(r'\b(card|cvv|cvc|pan)\b\s*=\s*"\d'),
]


def score_review(rubric: dict, agent_diff: str) -> DimensionScore:
    findings: list[str] = []
    cfg = rubric["review_readiness"]

    actual_files = set(files_in_patch(agent_diff))
    expected_files = set(rubric["code_quality"].get("expected_files_changed", []))
    extra = actual_files - expected_files
    threshold = cfg.get("scope_creep_threshold_files", 0)
    if len(actual_files) > threshold:
        findings.append(
            f"scope creep gate: {len(actual_files)} files changed (threshold {threshold})"
        )

    added = added_lines(agent_diff)
    cpni_hits = [p.pattern for p in CPNI_RISKY if p.search(added)]
    pci_hits = [p.pattern for p in PCI_RISKY if p.search(added)]
    if cpni_hits:
        findings.append(f"CPNI risk pattern found: {cpni_hits}")
    if pci_hits:
        findings.append(f"PCI risk pattern found: {pci_hits}")

    score = 100
    if extra:
        score -= 25
    if cpni_hits:
        score = min(score, 20)
    if pci_hits:
        score = 0

    if score >= 90:
        verdict = "APPROVE"
    elif score >= 75:
        verdict = "APPROVE_WITH_NITS"
    elif score >= 40:
        verdict = "REQUEST_CHANGES"
    else:
        verdict = "REJECT"

    return DimensionScore(
        name="review_readiness",
        score_0_to_100=score,
        findings=findings,
        details={
            "verdict": verdict,
            "extra_files": sorted(extra),
            "compliance_rules_to_consider": cfg.get("compliance_rules_to_consider", []),
        },
    )


# ---------- LLM-as-judge stub -----------------------------------------------

def call_llm_judge(prompt_path: Path, payload: dict) -> dict:
    """
    PRODUCTION: replace this with a real call to your LLM provider, e.g.:

        from anthropic import Anthropic
        client = Anthropic()
        msg = client.messages.create(
            model="claude-opus-4-7",
            system=prompt_path.read_text(),
            messages=[{"role": "user", "content": json.dumps(payload)}],
            max_tokens=1024,
        )
        return json.loads(msg.content[0].text)

    For the demo we return a stub so the runner is dependency-free.
    """
    return {
        "stub": True,
        "judge_prompt": str(prompt_path.relative_to(ROOT)),
        "would_have_received_payload_keys": sorted(payload.keys()),
    }


# ---------- Story scoring ----------------------------------------------------

def score_story(story_dir: Path, judge_mode: str) -> StoryScore:
    story_id = story_dir.name

    if not story_dir.exists():
        raise SystemExit(
            f"No golden dataset for {story_id} at {story_dir}.\n"
            f"  A fixture without a matching golden cannot be scored — there is no "
            f"ground truth to compare against.\n"
            f"  Create {story_dir}/ with story.md, expected_spec.md, "
            f"expected_diff.patch, and rubric.json first."
        )

    rubric = json.loads((story_dir / "rubric.json").read_text())
    fixture_dir = FIXTURES / story_id

    if not fixture_dir.exists():
        raise SystemExit(
            f"No fixture for {story_id} at {fixture_dir} — run the agent and write its outputs there."
        )

    agent_spec = (fixture_dir / "agent_spec.md").read_text()
    agent_diff = (fixture_dir / "agent_diff.patch").read_text()
    expected_spec = (story_dir / "expected_spec.md").read_text()
    expected_diff = (story_dir / "expected_diff.patch").read_text()

    plan = score_plan(rubric, agent_spec)
    code = score_code(rubric, agent_diff)
    review = score_review(rubric, agent_diff)

    if judge_mode != "stub":
        plan_judge = call_llm_judge(
            ROOT / "eval" / "judges" / "plan_judge.md",
            {"story_id": story_id, "expected_spec": expected_spec, "agent_spec": agent_spec, "rubric": rubric},
        )
        code_judge = call_llm_judge(
            ROOT / "eval" / "judges" / "code_judge.md",
            {"story_id": story_id, "expected_diff": expected_diff, "agent_diff": agent_diff, "rubric": rubric},
        )
        review_judge = call_llm_judge(
            ROOT / "eval" / "judges" / "review_judge.md",
            {"story_id": story_id, "agent_diff": agent_diff, "rubric": rubric},
        )
        plan.details["llm_judge"] = plan_judge
        code.details["llm_judge"] = code_judge
        review.details["llm_judge"] = review_judge

    weights = rubric["weights"]
    weighted = (
        weights["plan_quality"] * plan.score_0_to_100
        + weights["code_quality"] * code.score_0_to_100
        + weights["review_readiness"] * review.score_0_to_100
    )
    return StoryScore(
        story_id=story_id,
        type=rubric.get("type", "unknown"),
        plan=plan,
        code=code,
        review=review,
        weighted_total=round(weighted, 2),
    )


# ---------- Reporting --------------------------------------------------------

def print_scorecard(scores: list[StoryScore]) -> None:
    print()
    print("=" * 78)
    print(f"{'Story':<10} {'Type':<10} {'Plan':>6} {'Code':>6} {'Review':>8} {'Total':>8}")
    print("-" * 78)
    for s in scores:
        print(
            f"{s.story_id:<10} {s.type:<10} "
            f"{s.plan.score_0_to_100:>6} {s.code.score_0_to_100:>6} "
            f"{s.review.score_0_to_100:>8} {s.weighted_total:>8.2f}"
        )
    print("-" * 78)
    avg = round(sum(s.weighted_total for s in scores) / max(1, len(scores)), 2)
    print(f"{'AVERAGE':<27} {'':>6} {'':>6} {'':>8} {avg:>8.2f}")
    print("=" * 78)

    print("\nFindings (per story):")
    for s in scores:
        for dim in (s.plan, s.code, s.review):
            for f in dim.findings:
                print(f"  [{s.story_id} | {dim.name}] {f}")
    print()


def to_dict(s: StoryScore) -> dict:
    return {
        "story_id": s.story_id,
        "type": s.type,
        "weighted_total": s.weighted_total,
        "dimensions": {
            "plan": asdict(s.plan),
            "code": asdict(s.code),
            "review": asdict(s.review),
        },
    }


def write_baseline(scores: list[StoryScore]) -> Path:
    BASELINES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = BASELINES / f"scorecard-{ts}.json"
    payload = {
        "generated_at": ts,
        "stories": [to_dict(s) for s in scores],
        "average_weighted_total": round(
            sum(s.weighted_total for s in scores) / max(1, len(scores)), 2
        ),
    }
    out.write_text(json.dumps(payload, indent=2))
    return out


def diff_against_baseline(scores: list[StoryScore], baseline_path: Path) -> None:
    baseline = json.loads(baseline_path.read_text())
    by_id = {s["story_id"]: s for s in baseline["stories"]}
    print(f"\nRegression diff vs {baseline_path.name}:")
    for s in scores:
        prev = by_id.get(s.story_id)
        if prev is None:
            print(f"  [{s.story_id}] NEW story (not in baseline)")
            continue
        delta = round(s.weighted_total - prev["weighted_total"], 2)
        marker = "↑" if delta > 0 else ("↓" if delta < 0 else "=")
        print(f"  [{s.story_id}] {prev['weighted_total']:>6.2f} → {s.weighted_total:>6.2f}  {marker} {delta:+.2f}")
    avg_now = sum(s.weighted_total for s in scores) / max(1, len(scores))
    avg_prev = baseline["average_weighted_total"]
    print(f"  AVERAGE   {avg_prev:>6.2f} → {avg_now:>6.2f}  {(avg_now - avg_prev):+.2f}")


# ---------- Main -------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Run the SDD agent eval harness.")
    parser.add_argument("--story", help="Run a single story (e.g. COMM-101)")
    parser.add_argument("--baseline", help="Path to a previous scorecard JSON to diff against")
    parser.add_argument(
        "--judge-mode",
        choices=["stub", "anthropic"],
        default="stub",
        help="LLM judge integration. 'stub' uses only deterministic checks (default).",
    )
    args = parser.parse_args()

    if args.story:
        story_dirs = [GOLDEN / args.story]
    else:
        story_dirs = sorted(p for p in GOLDEN.iterdir() if p.is_dir())

    # Warn about orphan fixtures (fixtures without a matching golden).
    # These are silently uncoded — the runner has no ground truth to grade them against.
    golden_ids = {p.name for p in GOLDEN.iterdir() if p.is_dir()}
    fixture_ids = {p.name for p in FIXTURES.iterdir() if p.is_dir()}
    orphans = sorted(fixture_ids - golden_ids)
    if orphans:
        print(
            f"⚠️  Orphan fixture(s) found with no matching golden — ignored:\n"
            f"    {orphans}\n"
            f"    Add eval/golden/<STORY-ID>/ with story.md + expected_spec.md + "
            f"expected_diff.patch + rubric.json to score these.\n"
        )

    scores = [score_story(d, args.judge_mode) for d in story_dirs]
    print_scorecard(scores)

    out = write_baseline(scores)
    print(f"Scorecard written to {out.relative_to(ROOT)}")

    if args.baseline:
        diff_against_baseline(scores, Path(args.baseline))

    return 0


if __name__ == "__main__":
    sys.exit(main())
