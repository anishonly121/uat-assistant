"""Command line: uat coverage | triage | file | report | eval"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import TypeAdapter

from . import __version__
from .coverage import check_coverage, check_coverage_llm
from .evaluate import evaluate, scorecard_md
from .github_issues import GitHubIssues, file_drafts, issue_body
from .llm import AnthropicClient, LLMError
from .loaders import load_release_notes, load_results_csv, load_sheets, results_from_sheet
from .models import CoverageItem, DefectDraft
from .report import coverage_md, drafts_md, summary_md
from .triage import clarify, improve_wording, triage

DRAFTS = TypeAdapter(list[DefectDraft])
COVERAGE = TypeAdapter(list[CoverageItem])


def _write(text: str, path: str | None) -> None:
    if path:
        Path(path).write_text(text, encoding="utf-8")
        print(f"Wrote {path}", file=sys.stderr)
    else:
        sys.stdout.write(text)


def _llm(args) -> AnthropicClient | None:
    if not getattr(args, "llm", False):
        return None
    return AnthropicClient(model=args.model)


def cmd_coverage(args) -> int:
    reqs = load_release_notes(args.notes)
    cases = load_sheets(args.sheet)
    client = _llm(args)
    items = check_coverage_llm(reqs, cases, client) if client else check_coverage(reqs, cases)
    _write(coverage_md(items), args.out)
    if args.json:
        Path(args.json).write_bytes(COVERAGE.dump_json(items, indent=2))
        print(f"Wrote {args.json}", file=sys.stderr)
    return 0


def cmd_triage(args) -> int:
    cases = load_sheets(args.sheet)
    if args.results:
        results = load_results_csv(args.results)
    else:
        results = results_from_sheet(load_sheets(args.manual))
    drafts = triage(results, cases, build=args.build or "", environment=args.environment or "")
    client = _llm(args)
    if client:
        drafts = improve_wording(drafts, client)
    if args.interactive:
        drafts = clarify(drafts, input)
    Path(args.out).write_bytes(DRAFTS.dump_json(drafts, indent=2))
    print(f"Wrote {args.out}", file=sys.stderr)
    if args.md:
        _write(drafts_md(drafts), args.md)
    ready = sum(d.readiness.value == "ready" for d in drafts)
    print(f"{len(drafts)} failed tests, {ready} ready to raise.", file=sys.stderr)
    return 0


def cmd_file(args) -> int:
    drafts = DRAFTS.validate_json(Path(args.drafts).read_bytes())
    issues = None if args.dry_run else GitHubIssues(args.repo)

    def approve(d: DefectDraft) -> bool:
        print("\n" + "=" * 70)
        print(d.title)
        print(f"Severity {d.severity}, priority {d.priority}, build {d.build}")
        print(f"Expected: {d.expected}\nActual:   {d.actual}")
        if args.dry_run:
            print("\n--- issue body preview ---\n" + issue_body(d))
        where = args.repo or "the repo"
        return input(f"\nCreate this issue on {where}? [y/N] ").strip().lower() == "y"

    outcomes = file_drafts(drafts, approve, issues)
    print()
    for o in outcomes:
        print(f"{o.step_id}: {o.action}. {o.detail}")
    return 0


def cmd_report(args) -> int:
    results = load_results_csv(args.results)
    drafts = DRAFTS.validate_json(Path(args.drafts).read_bytes()) if args.drafts else []
    coverage = COVERAGE.validate_json(Path(args.coverage).read_bytes()) if args.coverage else None
    _write(summary_md(results, drafts, coverage), args.out)
    return 0


def cmd_eval(args) -> int:
    scores = evaluate(args.example)
    _write(scorecard_md(scores), args.out)
    return 0 if all(s.ok for s in scores) else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="uat", description="UAT Assistant")
    p.add_argument("--version", action="version", version=f"uat-assistant {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    def llm_flags(sp):
        sp.add_argument("--llm", action="store_true", help="use an LLM as well as the rules (needs ANTHROPIC_API_KEY)")
        sp.add_argument("--model", help="model name, default from UAT_MODEL or the built-in default")

    c = sub.add_parser("coverage", help="check release-note requirements against the test sheet")
    c.add_argument("--notes", required=True, help="release notes (.md)")
    c.add_argument("--sheet", required=True, action="append", help="test sheet (.xlsx), can repeat")
    c.add_argument("-o", "--out", help="write Markdown here instead of the screen")
    c.add_argument("--json", help="also write the result as JSON")
    llm_flags(c)
    c.set_defaults(func=cmd_coverage)

    t = sub.add_parser("triage", help="turn failed tests into bug drafts")
    t.add_argument("--sheet", required=True, action="append", help="test sheet (.xlsx), can repeat")
    src = t.add_mutually_exclusive_group(required=True)
    src.add_argument("--results", help="automated results.csv")
    src.add_argument("--manual", action="append", help="a tester's filled-in sheet (.xlsx)")
    t.add_argument("--build", help="only failures from this build, e.g. 1.1.0")
    t.add_argument("--environment", help="text for the Environment field")
    t.add_argument("--interactive", action="store_true", help="ask the tester for missing details")
    t.add_argument("-o", "--out", default="drafts.json")
    t.add_argument("--md", help="also write the drafts as Markdown")
    llm_flags(t)
    t.set_defaults(func=cmd_triage)

    f = sub.add_parser("file", help="raise ready drafts as GitHub issues, one approval at a time")
    f.add_argument("drafts", help="drafts.json from `uat triage`")
    f.add_argument("--repo", help="owner/name")
    f.add_argument("--dry-run", action="store_true", help="show what would be raised, create nothing")
    f.set_defaults(func=cmd_file)

    r = sub.add_parser("report", help="one-page UAT status summary")
    r.add_argument("--results", required=True)
    r.add_argument("--drafts")
    r.add_argument("--coverage", help="coverage JSON from `uat coverage --json`")
    r.add_argument("-o", "--out")
    r.set_defaults(func=cmd_report)

    e = sub.add_parser("eval", help="score the tool against an example's answer key")
    e.add_argument("--example", default="examples/northwind")
    e.add_argument("-o", "--out")
    e.set_defaults(func=cmd_eval)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "file" and not args.dry_run and not args.repo:
        print("Give --repo owner/name, or use --dry-run.", file=sys.stderr)
        return 2
    try:
        return args.func(args)
    except (LLMError, ValueError, FileNotFoundError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
