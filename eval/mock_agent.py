#!/usr/bin/env python3
"""Mock agent — pretends to be the AI agent so you can SEE the dynamic flow.

The framework only makes sense once you can watch the fixture files change
and the scores move. A real AI agent would: read a JIRA story, "think",
produce code, write it to disk. This mock skips the "thinking" part and
just stamps out fixtures of varying quality so you can watch the scorer
react.

Three "agent versions" you can swap between to simulate "the team upgraded
the agent and re-ran the eval":

    --version good   : agent produces output matching the golden expected_*  → high scores
    --version buggy  : agent forgets to write the test files                 → code_quality drops
    --version creep  : agent works on more files than the spec allows        → review_readiness drops
    --version demo   : restore the original pedagogical mix (101 good, 102 buggy, 103 creep)

Usage:
    python3 eval/mock_agent.py --version good      # all 3 stories perfect
    python3 eval/runners/run_eval.py               # → all scores = 100

    python3 eval/mock_agent.py --version buggy     # simulate a regressed agent
    python3 eval/runners/run_eval.py               # → code_quality drops

    python3 eval/mock_agent.py --version demo      # restore the original demo
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "eval" / "golden"
FIXTURES = ROOT / "eval" / "fixtures"

EXTRA_FILE_DIFF = """
diff --git a/app/src/main/java/com/example/commerce/util/StrayHelper.java b/app/src/main/java/com/example/commerce/util/StrayHelper.java
new file mode 100644
--- /dev/null
+++ b/app/src/main/java/com/example/commerce/util/StrayHelper.java
@@ -0,0 +1,5 @@
+package com.example.commerce.util;
+
+public class StrayHelper {
+    // Scope creep — agent added a file not in the spec.
+}
"""


def _ensure(story_id: str) -> tuple[Path, Path]:
    src = GOLDEN / story_id
    if not src.exists():
        raise SystemExit(f"No golden for {story_id} at {src}")
    dst = FIXTURES / story_id
    dst.mkdir(parents=True, exist_ok=True)
    return src, dst


def write_good(story_id: str) -> None:
    """Perfect agent: copies golden expected_* verbatim → high scores."""
    src, dst = _ensure(story_id)
    (dst / "agent_spec.md").write_text((src / "expected_spec.md").read_text())
    (dst / "agent_diff.patch").write_text((src / "expected_diff.patch").read_text())


def write_buggy(story_id: str) -> None:
    """Buggy agent: forgets the test-file portion of the diff → code_quality drops."""
    src, dst = _ensure(story_id)
    spec = (src / "expected_spec.md").read_text()
    diff = (src / "expected_diff.patch").read_text()

    # Strip every `diff --git ... Test.java` section out of the patch.
    out: list[str] = []
    skipping = False
    for line in diff.splitlines():
        if line.startswith("diff --git"):
            skipping = "Test.java" in line
        if not skipping:
            out.append(line)

    (dst / "agent_spec.md").write_text(spec)
    (dst / "agent_diff.patch").write_text("\n".join(out))


def write_creep(story_id: str) -> None:
    """Scope-creep agent: copies expected + adds an unrelated stray file."""
    src, dst = _ensure(story_id)
    spec = (src / "expected_spec.md").read_text()
    diff = (src / "expected_diff.patch").read_text()
    (dst / "agent_spec.md").write_text(spec)
    (dst / "agent_diff.patch").write_text(diff + EXTRA_FILE_DIFF)


def write_demo(story_id: str) -> None:
    """Restore the original pedagogical mix used by the docs."""
    if story_id == "COMM-101":
        write_good(story_id)
    elif story_id == "COMM-102":
        write_buggy(story_id)
    elif story_id == "COMM-103":
        write_creep(story_id)
    else:
        # Unknown story — default to good so the runner has something valid.
        write_good(story_id)


VERSIONS = {
    "good": write_good,
    "buggy": write_buggy,
    "creep": write_creep,
    "demo": write_demo,
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", required=True, choices=list(VERSIONS),
        help="Which simulated agent version to run.",
    )
    parser.add_argument(
        "--story",
        help="Only generate this one story (default: all goldens under eval/golden/).",
    )
    args = parser.parse_args()

    if args.story:
        ids = [args.story]
    else:
        ids = sorted(p.name for p in GOLDEN.iterdir() if p.is_dir())

    writer = VERSIONS[args.version]
    for sid in ids:
        writer(sid)
        print(f"  [{args.version:>5}] wrote eval/fixtures/{sid}/agent_spec.md + agent_diff.patch")

    print(f"\nNext: python3 eval/runners/run_eval.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
