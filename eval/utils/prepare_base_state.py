#!/usr/bin/env python3
"""Prepare a pre-fix snapshot of app/ so the agent can be evaluated against it.

This solves "base-state divergence" — the central design problem in code-agent
evals. The eval question is:

    "Given JIRA ticket COMM-XXX, would the agent produce the right fix?"

That question only makes sense if the agent sees the codebase as it was
BEFORE the fix was merged. If the fix is already in main, the agent has
nothing to do, the diff is empty, the eval is meaningless.

This script gives you three ways to produce the pre-fix snapshot:

  --strategy git-checkout    Checkout the rubric's base_commit SHA.
                             Production-grade. Requires base_commit to be a
                             real SHA and the repo to be a real git repo.

  --strategy reverse-apply   Take the CURRENT state of app/ (whatever it
                             is) and reverse-apply expected_diff.patch.
                             Works even when base_commit is a placeholder.
                             This is the elegant trick: knowing the fix is
                             enough to reconstruct the pre-fix state.

  --strategy verify-only     Don't copy anything. Just check whether the
                             current app/ matches the expected pre-fix
                             state. Useful in CI to refuse to run the eval
                             against a polluted base.

Output: a snapshot directory at .snapshots/<STORY-ID>/ containing app/ in
the pre-fix state. The Stage C sandbox should mount THIS, not the live app/.

Usage:
    python3 eval/utils/prepare_base_state.py --story COMM-102 --strategy reverse-apply
    python3 eval/utils/prepare_base_state.py --story COMM-102 --strategy verify-only
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "app"
GOLDEN = ROOT / "eval" / "golden"
SNAPSHOTS = ROOT / "eval" / ".snapshots"


def _ensure_story(story_id: str) -> dict:
    rubric_path = GOLDEN / story_id / "rubric.json"
    if not rubric_path.exists():
        raise SystemExit(f"No golden for {story_id} at {rubric_path}")
    return json.loads(rubric_path.read_text())


def _snapshot_dir(story_id: str) -> Path:
    return SNAPSHOTS / story_id


def strategy_git_checkout(story_id: str, rubric: dict) -> int:
    """Checkout rubric['base_commit'] into a fresh snapshot worktree."""
    sha = rubric.get("base_commit")
    if not sha or sha.startswith("PRE-"):
        raise SystemExit(
            f"{story_id}.rubric.base_commit is a placeholder ('{sha}'). "
            f"Replace with a real SHA, or use --strategy reverse-apply."
        )
    dest = _snapshot_dir(story_id)
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "worktree", "add", "--detach", str(dest), sha],
        cwd=ROOT, check=True,
    )
    print(f"✅ Snapshot for {story_id} at {dest.relative_to(ROOT)} (commit {sha})")
    return 0


def strategy_reverse_apply(story_id: str, rubric: dict) -> int:
    """Copy current app/ → snapshot, then reverse-apply expected_diff.patch.

    This recreates the pre-fix state from the post-fix state. Works no matter
    what's in main, as long as the expected_diff cleanly reverses.
    """
    diff_path = GOLDEN / story_id / "expected_diff.patch"
    dest = _snapshot_dir(story_id)
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(APP, dest / "app")

    # Reverse-apply the diff. `patch -R` does the reverse.
    result = subprocess.run(
        ["patch", "-R", "-p1", "--silent", "--dry-run", "-i", str(diff_path)],
        cwd=dest, capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(
            f"⚠️  Dry-run reverse-apply failed — the diff doesn't cleanly reverse from current app/.\n"
            f"   This usually means: (a) the fix is NOT in main (so there's nothing to reverse — \n"
            f"       you can already use app/ directly), or (b) main has drifted since the fix was \n"
            f"       merged. For case (b), use --strategy git-checkout against the real base_commit.\n"
            f"   patch output:\n{result.stderr}"
        )
        return 1

    # Real apply now that dry-run succeeded
    subprocess.run(
        ["patch", "-R", "-p1", "-i", str(diff_path)],
        cwd=dest, check=True,
    )
    print(f"✅ Snapshot for {story_id} at {dest.relative_to(ROOT)} (reverse-applied {diff_path.name})")
    return 0


def strategy_verify_only(story_id: str, rubric: dict) -> int:
    """Check whether current app/ matches the pre-fix state for this story.

    Heuristic: every string in rubric.code_quality.must_contain_code is
    something the agent's diff is REQUIRED to introduce. If any of those
    strings already exists in the expected_files_changed under app/, the
    fix is (at least partially) merged → eval would be invalid.

    Why not just forward-apply the patch as a dry-run? Because that requires
    the patches to be strictly valid unified-diff format. The demo patches
    are hand-written and don't parse cleanly. In production with real
    `git format-patch` output, a forward-apply dry-run is the more rigorous
    check; this heuristic is the pragmatic alternative.
    """
    cq = rubric.get("code_quality", {})
    must_have = cq.get("must_contain_code", [])
    expected_files = cq.get("expected_files_changed", [])

    if not must_have or not expected_files:
        print(f"⚠️  {story_id}: rubric has no must_contain_code / expected_files_changed to check.")
        return 0

    already_present: list[tuple[str, str]] = []
    for rel_path in expected_files:
        f = ROOT / rel_path
        if not f.exists():
            continue  # file doesn't exist yet → certainly pre-fix
        content = f.read_text()
        for needle in must_have:
            if needle in content:
                already_present.append((rel_path, needle))

    if not already_present:
        print(
            f"✅ {story_id}: app/ is in the pre-fix state — none of the required-by-fix strings "
            f"({len(must_have)}) appear in the files the fix would touch. Eval is VALID against current app/."
        )
        return 0

    print(
        f"❌ {story_id}: app/ is NOT in the pre-fix state — the fix appears to be already merged.\n"
        f"   Found {len(already_present)} required-by-fix string(s) already present in source:\n"
    )
    for rel_path, needle in already_present[:5]:
        print(f"     {rel_path}: contains '{needle}'")
    if len(already_present) > 5:
        print(f"     ...and {len(already_present) - 5} more.")
    print(
        f"\n   Eval against current app/ would be INVALID (base-state divergence).\n"
        f"   Use --strategy reverse-apply or --strategy git-checkout to produce a clean snapshot."
    )
    return 1


STRATEGIES = {
    "git-checkout": strategy_git_checkout,
    "reverse-apply": strategy_reverse_apply,
    "verify-only": strategy_verify_only,
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--story", required=True, help="Story ID, e.g. COMM-102")
    parser.add_argument(
        "--strategy",
        required=True,
        choices=list(STRATEGIES),
        help="How to produce the pre-fix snapshot.",
    )
    args = parser.parse_args()
    rubric = _ensure_story(args.story)
    return STRATEGIES[args.strategy](args.story, rubric)


if __name__ == "__main__":
    sys.exit(main())
