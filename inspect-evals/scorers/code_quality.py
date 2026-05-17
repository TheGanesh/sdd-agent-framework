"""Code-quality scorer — deterministic.

Ports score_code() from ../eval/runners/run_eval.py. Checks that the candidate
diff:
  - touches the expected files (and only those)
  - contains required substrings (and avoids forbidden ones)
  - includes the required test method names

Expects the candidate output to be a unified diff patch in state.output.completion.
"""

from __future__ import annotations

import re

from inspect_ai.scorer import Score, Scorer, Target, accuracy, mean, scorer, stderr
from inspect_ai.solver import TaskState

_DIFF_FILE_RE = re.compile(r"^\+\+\+ b/(.+)$", re.MULTILINE)


def _files_in_patch(patch: str) -> list[str]:
    return [
        m.group(1).strip()
        for m in _DIFF_FILE_RE.finditer(patch)
        if m.group(1).strip() != "/dev/null"
    ]


def _added_lines(patch: str) -> str:
    return "\n".join(
        line[1:]
        for line in patch.splitlines()
        if line.startswith("+") and not line.startswith("+++")
    )


@scorer(metrics=[accuracy(), mean(), stderr()])
def code_quality() -> Scorer:
    async def score(state: TaskState, target: Target) -> Score:
        diff = state.output.completion or ""
        rubric = state.metadata.get("rubric", {})
        cfg = rubric.get("code_quality", {})

        expected_files = set(cfg.get("expected_files_changed", []))
        actual_files = set(_files_in_patch(diff))
        missing_files = expected_files - actual_files
        extra_files = actual_files - expected_files
        max_files = cfg.get("max_files_changed")

        added = _added_lines(diff)
        must_have = cfg.get("must_contain_code", [])
        must_have_hits = [s for s in must_have if s in added]
        must_not = cfg.get("must_not_contain_code", [])
        forbidden = [s for s in must_not if s in added]

        test_methods = cfg.get("tests_must_include", [])
        tests_present = [t for t in test_methods if t in diff]

        file_score = 100.0 * (1 - len(missing_files) / max(1, len(expected_files)))
        if extra_files:
            file_score -= 15.0 * len(extra_files)
        must_have_score = 100.0 * len(must_have_hits) / max(1, len(must_have))
        must_have_score -= 25.0 * len(forbidden)
        test_score = 100.0 * len(tests_present) / max(1, len(test_methods))

        raw = 0.4 * file_score + 0.3 * must_have_score + 0.3 * test_score
        value = max(0.0, min(1.0, raw / 100.0))

        findings = []
        if missing_files:
            findings.append(f"missing expected files: {sorted(missing_files)}")
        if extra_files:
            findings.append(f"scope creep — extra files: {sorted(extra_files)}")
        if max_files is not None and len(actual_files) > max_files:
            findings.append(f"too many files changed: {len(actual_files)} > {max_files}")
        if forbidden:
            findings.append(f"forbidden substrings present: {forbidden}")
        tests_missing = [t for t in test_methods if t not in diff]
        if tests_missing:
            findings.append(f"required tests missing: {tests_missing}")

        return Score(
            value=value,
            answer=diff[:300],
            explanation="; ".join(findings) if findings else "all code_quality checks passed",
            metadata={
                "expected_files_hit": f"{len(expected_files - missing_files)}/{len(expected_files)}",
                "extra_files": sorted(extra_files),
                "must_have_hits": f"{len(must_have_hits)}/{len(must_have)}",
                "tests_present": f"{len(tests_present)}/{len(test_methods)}",
                "forbidden_present": forbidden,
            },
        )

    return score
