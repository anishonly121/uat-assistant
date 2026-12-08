"""Read test sheets (.xlsx), automated results (.csv) and release notes (.md)."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from openpyxl import load_workbook

from .models import Requirement, RunResult, TestCase

# Sheet header -> TestCase field. Matching ignores case, spaces and underscores.
SHEET_COLUMNS = {
    "stepid": "step_id",
    "feature": "feature",
    "whattodo": "what_to_do",
    "expectedresult": "expected_result",
    "testdata": "test_data",
    "impact": "impact",
    "likelihood": "likelihood",
    "riskscore": "risk_score",
    "smoke": "smoke",
    "status": "status",
    "notes": "notes",
}

# Release note sections that describe what did NOT change, so there is nothing new to test.
SKIP_SECTIONS = {"unchanged in this release", "known issues", "upgrade notes"}
# Words that make a line hard to check by hand in UAT. These get flagged for a decision instead.
UNTESTABLE_HINTS = ("performance", "behind the scenes", "under the hood", "stability")
# Words dropped from a heading to get the feature name ("Free cancellation filter" -> "Free cancellation").
HEADING_TAIL_WORDS = {"filter", "filters", "badge", "badges", "page", "screen", "option", "options", "feature"}


def _norm(header: object) -> str:
    return re.sub(r"[\s_]", "", str(header or "")).lower()


def load_sheet(path: str | Path, sheet_name: str = "Tests") -> list[TestCase]:
    """Load every row with a StepID from the given worksheet."""
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet_name] if sheet_name in wb.sheetnames else wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = [_norm(h) for h in next(rows)]
    index = {SHEET_COLUMNS[h]: i for i, h in enumerate(header) if h in SHEET_COLUMNS}
    missing = {"step_id", "feature", "what_to_do", "expected_result"} - index.keys()
    if missing:
        raise ValueError(f"{path}: missing column(s) {', '.join(sorted(missing))}")

    cases: list[TestCase] = []
    for row in rows:
        value = {field: row[i] if i < len(row) else None for field, i in index.items()}
        if not value.get("step_id"):
            continue
        cases.append(
            TestCase(
                step_id=str(value["step_id"]).strip(),
                feature=str(value.get("feature") or "").strip(),
                what_to_do=str(value.get("what_to_do") or "").strip(),
                expected_result=str(value.get("expected_result") or "").strip(),
                test_data=str(value.get("test_data") or "").strip(),
                impact=_to_int(value.get("impact")),
                likelihood=_to_int(value.get("likelihood")),
                risk_score=_to_int(value.get("risk_score")),
                smoke=str(value.get("smoke") or "").strip().lower() in {"yes", "y", "true", "1"},
                status=str(value.get("status") or "Not run").strip(),
                notes=str(value.get("notes") or "").strip(),
                sheet=Path(path).name,
            )
        )
    wb.close()
    return cases


def load_sheets(paths: list[str | Path]) -> list[TestCase]:
    cases: list[TestCase] = []
    for p in paths:
        cases.extend(load_sheet(p))
    return cases


def _to_int(v: object) -> int | None:
    try:
        return int(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def load_results_csv(path: str | Path) -> list[RunResult]:
    """Load a results.csv with columns StepID, Feature, Status, Message, DurationSeconds, RunDate, Build."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        results = []
        for row in reader:
            duration = row.get("DurationSeconds") or ""
            results.append(
                RunResult(
                    step_id=(row.get("StepID") or "").strip(),
                    feature=(row.get("Feature") or "").strip(),
                    status=(row.get("Status") or "").strip(),
                    message=(row.get("Message") or "").strip(),
                    duration_seconds=float(duration) if duration else None,
                    run_date=(row.get("RunDate") or "").strip(),
                    build=(row.get("Build") or "").strip(),
                )
            )
    return results


def results_from_sheet(cases: list[TestCase], build: str = "") -> list[RunResult]:
    """Turn a tester's filled-in sheet (Status and Notes columns) into results."""
    out = []
    for c in cases:
        if c.status.lower() in {"pass", "fail", "failed", "blocked"}:
            out.append(
                RunResult(
                    step_id=c.step_id,
                    feature=c.feature,
                    status=c.status,
                    message=c.notes,
                    build=build or build_from_text(c.what_to_do),
                    source="manual",
                )
            )
    return out


def build_from_text(text: str) -> str:
    """Find the build in a URL such as .../v2/results.html. Returns 'v2', or '' if there is none."""
    m = re.search(r"/(v\d+)/", text)
    return m.group(1) if m else ""


def feature_term(heading: str) -> str:
    words = heading.split()
    while words and words[-1].lower() in HEADING_TAIL_WORDS:
        words.pop()
    return " ".join(words) if words else heading


def load_release_notes(path: str | Path) -> list[Requirement]:
    """Turn each bullet under a new-feature or improvement heading into a requirement."""
    section = ""
    sub = ""
    reqs: list[Requirement] = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("## "):
            section, sub = line[3:].strip(), ""
            continue
        if line.startswith("### "):
            sub = line[4:].strip()
            continue
        if not line.startswith(("- ", "* ")) or section.lower() in SKIP_SECTIONS:
            continue
        text = line[2:].strip()
        bold = [t.strip() for t in re.findall(r"\*\*(.+?)\*\*", text)]
        plain = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        term = feature_term(sub) if sub else ""
        keys = [b for b in bold if b.lower() != term.lower()]
        reqs.append(
            Requirement(
                id=f"REQ-{len(reqs) + 1:02d}",
                section=f"{section} > {sub}" if sub else section,
                text=plain,
                feature_term=term,
                key_terms=keys,
                testable=not any(h in plain.lower() for h in UNTESTABLE_HINTS),
            )
        )
    return reqs
