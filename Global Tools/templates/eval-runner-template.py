"""Reusable Outside-Judge AI Eval Runner template (zero external dependencies).

Copy into `[Project]/toolbox/eval_<project>.py`, populate CASES with golden prompts/outputs,
and run `python eval_<project>.py` as part of your Proof Gate and CI pipeline.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class EvalCase:
    """One deterministic check against an AI prompt or generated response."""

    name: str
    output: str
    max_words: int | None = None
    must_contain: list[str] = field(default_factory=list)
    must_not_contain: list[str] = field(default_factory=list)
    custom_check: Callable[[str], tuple[bool, str]] | None = None


def evaluate_case(case: EvalCase) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    words = len(case.output.split())
    if case.max_words is not None and words > case.max_words:
        reasons.append(f"word count {words} exceeds max_words={case.max_words}")

    low = case.output.lower()
    for needle in case.must_contain:
        if needle.lower() not in low:
            reasons.append(f"missing required text: {needle!r}")
    for banned in case.must_not_contain:
        if banned.lower() in low:
            reasons.append(f"contains forbidden text: {banned!r}")

    if case.custom_check is not None:
        ok, msg = case.custom_check(case.output)
        if not ok:
            reasons.append(msg)

    return (len(reasons) == 0), reasons


def run_eval_suite(cases: list[EvalCase]) -> int:
    passed = 0
    failed = 0
    for case in cases:
        ok, reasons = evaluate_case(case)
        if ok:
            passed += 1
            print(f"PASS [{case.name}]")
        else:
            failed += 1
            print(f"FAIL [{case.name}]: {'; '.join(reasons)}")
    print(f"\nEval summary: {passed}/{len(cases)} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sample_cases = [
        EvalCase(
            name="example_concise_reply",
            output="Weekly volume: 42 mi. Keep tomorrow easy Z1-Z2.",
            max_words=50,
            must_contain=["42 mi"],
            must_not_contain=["As an AI language model"],
        )
    ]
    sys.exit(run_eval_suite(sample_cases))
