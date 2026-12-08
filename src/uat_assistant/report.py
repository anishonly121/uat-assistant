"""Markdown output for coverage, bug drafts and a one-page UAT status summary."""

from __future__ import annotations

from collections import Counter

from .models import Coverage, CoverageItem, DefectDraft, Readiness, RunResult


def _n(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def coverage_md(items: list[CoverageItem], title: str = "Coverage check") -> str:
    counts = Counter(i.status for i in items)
    lines = [
        f"# {title}",
        "",
        f"{_n(len(items), 'requirement', 'requirements')}: {counts[Coverage.covered]} covered, "
        f"{counts[Coverage.partly]} partly covered, {counts[Coverage.not_covered]} not covered, "
        f"{_n(counts[Coverage.needs_decision], 'needs', 'need')} a decision.",
        "",
        "| ID | Requirement | Status | Tests | Why |",
        "|---|---|---|---|---|",
    ]
    for i in items:
        lines.append(
            f"| {i.requirement.id} | {_cell(i.requirement.text)} | {i.status.value} | "
            f"{', '.join(i.tests) or '-'} | {_cell(i.reason)} |"
        )
    gaps = [i for i in items if i.suggested_test]
    if gaps:
        lines += ["", "## Suggested new rows", ""]
        lines += [f"- **{i.requirement.id}:** {i.suggested_test}" for i in gaps]
    return "\n".join(lines) + "\n"


def drafts_md(drafts: list[DefectDraft]) -> str:
    ready = [d for d in drafts if d.readiness == Readiness.ready]
    lines = [
        "# Bug drafts",
        "",
        f"{_n(len(drafts), 'failed test', 'failed tests')}: {len(ready)} ready to raise, "
        f"{_n(len(drafts) - len(ready), 'needs', 'need')} something first.",
        "",
    ]
    for d in drafts:
        lines += [
            f"## {d.title}",
            "",
            f"- **Readiness:** {d.readiness.value}",
            f"- **Build:** {d.build or 'unknown'} | **Severity:** {d.severity} | **Priority:** {d.priority}",
            f"- **Expected:** {d.expected}",
            f"- **Actual:** {d.actual or '_not given yet_'}",
        ]
        if d.steps:
            lines.append("- **Steps:**")
            lines += [f"  {n}. {s}" for n, s in enumerate(d.steps, 1)]
        if d.questions:
            lines.append("- **Questions for the tester:**")
            lines += [f"  - {q}" for q in d.questions]
        lines.append("")
    return "\n".join(lines)


def summary_md(
    results: list[RunResult],
    drafts: list[DefectDraft],
    coverage: list[CoverageItem] | None = None,
    title: str = "UAT status",
) -> str:
    lines = [f"# {title}", ""]
    by_build: dict[str, Counter] = {}
    for r in results:
        by_build.setdefault(r.build or "unknown", Counter())[r.status.lower()] += 1
    lines += ["| Build | Run | Passed | Failed |", "|---|---|---|---|"]
    for build, c in sorted(by_build.items()):
        failed = c["fail"] + c["failed"]
        lines.append(f"| {build} | {sum(c.values())} | {c['pass']} | {failed} |")
    lines.append("")
    if drafts:
        ready = [d for d in drafts if d.readiness == Readiness.ready]
        rest = len(drafts) - len(ready)
        lines += [f"**Bugs:** {len(ready)} ready to raise, {_n(rest, 'needs', 'need')} info or a rerun.", ""]
        lines += [f"- {d.title} ({d.severity}, {d.readiness.value})" for d in drafts]
        lines.append("")
    if coverage:
        gaps = [i for i in coverage if i.status in (Coverage.not_covered, Coverage.partly)]
        lines += [f"**Coverage:** {_n(len(gaps), 'release-note line is', 'release-note lines are')} not fully tested.", ""]
        lines += [f"- {i.requirement.id} ({i.status.value}): {i.requirement.text}" for i in gaps]
        lines.append("")
    return "\n".join(lines)
