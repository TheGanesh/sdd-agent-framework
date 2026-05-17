"""Review-readiness scorer — deterministic.

Ports score_review() from ../eval/runners/run_eval.py. Flags:
  - scope creep (more files changed than the spec allows)
  - CPNI risk patterns (customer fields in log/error statements)
  - PCI risk patterns (card data literals)

CPNI or PCI hits are blocking — score drops to ≤ 0.2.
"""

from __future__ import annotations

import re

from inspect_ai.scorer import Score, Scorer, Target, accuracy, mean, scorer, stderr
from inspect_ai.solver import TaskState

from .code_quality import _added_lines, _files_in_patch

_CPNI_RISKY = [
    re.compile(r"log.*\bgetName\(\)"),
    re.compile(r"log.*\bgetEmail\(\)"),
    re.compile(r"log.*\bgetAddress\(\)"),
    re.compile(r'"message".*getName\(\)'),
    re.compile(r'"message".*getEmail\(\)'),
]

_PCI_RISKY = [
    re.compile(r'\b(card|cvv|cvc|pan)\b\s*=\s*"\d'),
]


@scorer(metrics=[accuracy(), mean(), stderr()])
def review_readiness() -> Scorer:
    async def score(state: TaskState, target: Target) -> Score:
        diff = state.output.completion or ""
        rubric = state.metadata.get("rubric", {})
        cfg = rubric.get("review_readiness", {})

        actual_files = set(_files_in_patch(diff))
        expected_files = set(
            rubric.get("code_quality", {}).get("expected_files_changed", [])
        )
        extra = actual_files - expected_files
        threshold = cfg.get("scope_creep_threshold_files", 0)

        added = _added_lines(diff)
        cpni_hits = [p.pattern for p in _CPNI_RISKY if p.search(added)]
        pci_hits = [p.pattern for p in _PCI_RISKY if p.search(added)]

        value = 1.0
        if extra:
            value -= 0.25
        if len(actual_files) > threshold:
            value -= 0.15
        if cpni_hits:
            value = min(value, 0.2)
        if pci_hits:
            value = 0.0
        value = max(0.0, value)

        if value >= 0.9:
            verdict = "APPROVE"
        elif value >= 0.75:
            verdict = "APPROVE_WITH_NITS"
        elif value >= 0.4:
            verdict = "REQUEST_CHANGES"
        else:
            verdict = "REJECT"

        findings = []
        if extra:
            findings.append(f"scope creep — extra files: {sorted(extra)}")
        if len(actual_files) > threshold:
            findings.append(
                f"file count {len(actual_files)} > scope_creep_threshold {threshold}"
            )
        if cpni_hits:
            findings.append(f"CPNI risk pattern: {cpni_hits}")
        if pci_hits:
            findings.append(f"PCI risk pattern: {pci_hits}")

        return Score(
            value=value,
            answer=verdict,
            explanation="; ".join(findings) if findings else "no review-readiness flags",
            metadata={
                "verdict": verdict,
                "extra_files": sorted(extra),
                "cpni_hits": cpni_hits,
                "pci_hits": pci_hits,
                "applicable_compliance_rules": cfg.get(
                    "compliance_rules_to_consider", []
                ),
            },
        )

    return score
