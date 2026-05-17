"""Plan-quality scorer — deterministic.

Ports score_plan() from ../eval/runners/run_eval.py to Inspect AI's @scorer
pattern. Checks that the candidate plan/spec mentions the files, keywords, and
acceptance criteria listed in the story's rubric.

Score is 0.0–1.0 (Inspect AI convention). The hand-rolled runner uses 0–100;
they're the same thing, scaled.
"""

from __future__ import annotations

import re

from inspect_ai.scorer import Score, Scorer, Target, accuracy, mean, scorer, stderr
from inspect_ai.solver import TaskState


@scorer(metrics=[accuracy(), mean(), stderr()])
def plan_quality() -> Scorer:
    async def score(state: TaskState, target: Target) -> Score:
        output = state.output.completion or ""
        rubric = state.metadata.get("rubric", {})
        cfg = rubric.get("plan_quality", {})

        must_files = cfg.get("must_mention_files", [])
        files_found = [f for f in must_files if f in output]
        files_missing = [f for f in must_files if f not in output]

        must_kw = cfg.get("must_mention_keywords", [])
        kw_found = [k for k in must_kw if k in output]
        kw_missing = [k for k in must_kw if k not in output]

        must_acs = cfg.get("must_cover_acs", [])
        ac_found = [
            a for a in must_acs if re.search(rf"\b{re.escape(a)}\b", output)
        ]
        ac_missing = [a for a in must_acs if a not in ac_found]

        total = (len(must_files) + len(must_kw) + len(must_acs)) or 1
        hits = len(files_found) + len(kw_found) + len(ac_found)
        value = hits / total

        findings = []
        if files_missing:
            findings.append(f"missing files: {files_missing}")
        if kw_missing:
            findings.append(f"missing keywords: {kw_missing}")
        if ac_missing:
            findings.append(f"missing ACs: {ac_missing}")

        return Score(
            value=value,
            answer=output[:300],
            explanation="; ".join(findings) if findings else "all plan_quality checks passed",
            metadata={
                "files_hit": f"{len(files_found)}/{len(must_files)}",
                "keywords_hit": f"{len(kw_found)}/{len(must_kw)}",
                "acs_hit": f"{len(ac_found)}/{len(must_acs)}",
                "files_missing": files_missing,
                "keywords_missing": kw_missing,
                "acs_missing": ac_missing,
            },
        )

    return score
