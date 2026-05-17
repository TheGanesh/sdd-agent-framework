"""Dataset loader: reads ../eval/golden/COMM-*/ into Inspect AI Samples.

The existing golden dataset format is reused as-is. Each golden directory
becomes one Sample whose:
  - input    = story.md text (the JIRA story)
  - target   = expected_spec.md text (the human-validated reference spec)
  - metadata = expected_diff.patch + rubric.json (consumed by scorers)
"""

from __future__ import annotations

import json
from pathlib import Path

from inspect_ai.dataset import MemoryDataset, Sample

ROOT = Path(__file__).resolve().parents[2]
GOLDEN_DIR = ROOT / "eval" / "golden"
CAPTURES_DIR = Path(__file__).resolve().parent / "captures"


def _load_golden_sample(story_dir: Path, captured_output: str | None = None) -> Sample:
    """Build one Sample from a golden directory."""
    story = (story_dir / "story.md").read_text()
    expected_spec = (story_dir / "expected_spec.md").read_text()
    expected_diff = (story_dir / "expected_diff.patch").read_text()
    rubric = json.loads((story_dir / "rubric.json").read_text())

    return Sample(
        id=story_dir.name,
        input=story,
        target=expected_spec,
        metadata={
            "story_id": story_dir.name,
            "story_type": rubric.get("type", "unknown"),
            "expected_spec": expected_spec,
            "expected_diff": expected_diff,
            "rubric": rubric,
            "captured_output": captured_output,
        },
    )


def load_golden_dataset(story_ids: list[str] | None = None) -> MemoryDataset:
    """Load all (or specified) golden tickets as Inspect Samples.

    Pass a list of story IDs (e.g. ["COMM-101", "COMM-102"]) to filter;
    omit to load every COMM-* directory under eval/golden/.
    """
    if not GOLDEN_DIR.exists():
        raise FileNotFoundError(f"Golden dataset not found at {GOLDEN_DIR}")

    if story_ids:
        story_dirs = [GOLDEN_DIR / sid for sid in story_ids]
    else:
        story_dirs = sorted(p for p in GOLDEN_DIR.iterdir() if p.is_dir())

    samples = [_load_golden_sample(d) for d in story_dirs]
    return MemoryDataset(samples=samples, name="commerce-api-goldens")


def load_capture_dataset() -> MemoryDataset:
    """Stage A: load goldens annotated with manual Windsurf-IDE captures.

    Each capture lives at:
      inspect-evals/dataset/captures/<STORY-ID>/captured_spec.md

    The captured_spec.md is what a human pasted in after running /plan in
    Windsurf for the corresponding golden story. The Solver is a no-op
    (returns the capture verbatim); the Scorer grades it.
    """
    samples = []
    for story_dir in sorted(p for p in GOLDEN_DIR.iterdir() if p.is_dir()):
        capture_path = CAPTURES_DIR / story_dir.name / "captured_spec.md"
        if not capture_path.exists():
            continue
        captured = capture_path.read_text()
        samples.append(_load_golden_sample(story_dir, captured_output=captured))
    if not samples:
        raise FileNotFoundError(
            f"No captures found under {CAPTURES_DIR}. Add at least one "
            f"captures/<STORY-ID>/captured_spec.md to evaluate Stage A."
        )
    return MemoryDataset(samples=samples, name="windsurf-manual-captures")
