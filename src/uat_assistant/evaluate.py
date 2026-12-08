"""Score the tool against a known answer key, so its accuracy is measured rather than claimed.

The Northwind example has three planted regressions and a set of release-note lines whose
correct coverage is known. See examples/northwind/expected.json.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .coverage import check_coverage
from .loaders import load_release_notes, load_results_csv, load_sheet, results_from_sheet
from .models import Readiness
from .triage import triage


@dataclass
class Score:
    name: str
    correct: int
    total: int
    misses: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.correct == self.total


def _coverage_score(name: str, items, expected: dict) -> Score:
    got = {i.requirement.id: i for i in items}
    misses = []
    for req_id, want in expected.items():
        status = want["status"] if isinstance(want, dict) else want
        item = got.get(req_id)
        if item is None or item.status.value != status:
            misses.append(f"{req_id}: expected {status}, got {item.status.value if item else 'nothing'}")
        elif isinstance(want, dict) and want.get("test") and want["test"] not in item.tests:
            misses.append(f"{req_id}: right status but {want['test']} not listed")
    return Score(name, len(expected) - len(misses), len(expected), misses)


def evaluate(example_dir: str | Path) -> list[Score]:
    root = Path(example_dir)
    exp = json.loads((root / "expected.json").read_text(encoding="utf-8"))
    notes = load_release_notes(root / exp["release_notes"])
    core = load_sheet(root / exp["core_sheet"])
    new_rows = load_sheet(root / exp["new_rows_sheet"])
    scores = [
        _coverage_score("Coverage, before new rows were added", check_coverage(notes, core),
                        exp["coverage_core_only"]),
        _coverage_score("Coverage, after new rows were added", check_coverage(notes, core + new_rows),
                        exp["coverage_with_new_rows"]),
    ]

    results = load_results_csv(root / exp["results"])
    for build, want in exp["failing_rows"].items():
        found = {d.step_id for d in triage(results, core + new_rows, build=build)}
        want_set = set(want)
        misses = [f"missed {s}" for s in sorted(want_set - found)]
        misses += [f"false alarm {s}" for s in sorted(found - want_set)]
        right = len(want_set & found)
        total = len(want_set | found)
        scores.append(Score(f"Failed rows drafted as bugs, build {build}", right, total, misses))
        ready = [d for d in triage(results, core + new_rows, build=build) if d.readiness == Readiness.ready]
        scores.append(Score(f"Automated drafts ready to raise, build {build}", len(ready), len(found),
                            [f"{d.step_id} not ready" for d in triage(results, core + new_rows, build=build)
                             if d.readiness != Readiness.ready]))

    manual = triage(results_from_sheet(load_sheet(root / exp["manual_run"])), core + new_rows)
    state = {d.step_id: d.readiness.value for d in manual}
    want_state = {s: "ready" for s in exp["manual_ready"]} | {s: "needs info" for s in exp["manual_needs_info"]}
    misses = [f"{s}: expected {w}, got {state.get(s, 'no draft')}" for s, w in want_state.items() if state.get(s) != w]
    misses += [f"{s}: unexpected draft" for s in state if s not in want_state]
    scores.append(Score("Manual run: vague notes sent back to the tester", len(want_state) - len(misses),
                        len(want_state), misses))
    return scores


def scorecard_md(scores: list[Score]) -> str:
    lines = ["| Check | Result | Notes |", "|---|---|---|"]
    for s in scores:
        result = f"{s.correct}/{s.total}" if s.total else "none expected, none found"
        lines.append(f"| {s.name} | {result} | {'; '.join(s.misses) or 'all correct'} |")
    return "\n".join(lines) + "\n"
