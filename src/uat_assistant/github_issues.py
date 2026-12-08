"""Raise approved drafts as GitHub issues.

Safety rules:
- Only drafts marked "ready" are offered.
- Every issue needs a "y" from a person. There is no flag to skip that.
- A draft is skipped if an open issue for the same StepID and build already exists.
- Nothing is ever edited or closed, only created.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable

import httpx

from .models import DefectDraft, Readiness

API = "https://api.github.com"


def issue_body(d: DefectDraft) -> str:
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(d.steps, 1)) or "_No steps in the sheet._"
    extra = ""
    if d.clarifications:
        extra = "\n\n**Tester's answers**\n\n" + "\n".join(
            f"- {q} {a}" for q, a in d.clarifications.items()
        )
    return (
        f"**Test:** {d.step_id} ({d.feature})  \n"
        f"**Build:** {d.build or 'unknown'}  \n"
        f"**Environment:** {d.environment}  \n"
        f"**Severity:** {d.severity}  \n"
        f"**Priority:** {d.priority}\n\n"
        f"**Steps to reproduce**\n\n{steps}\n\n"
        f"**Expected**\n\n{d.expected}\n\n"
        f"**Actual**\n\n{d.actual}\n\n"
        f"**Evidence from the run**\n\n```\n{d.evidence}\n```"
        f"{extra}\n\n"
        f"_Drafted by uat-assistant ({d.drafted_by}) and approved by a person before it was raised._"
    )


class GitHubIssues:
    def __init__(self, repo: str, token: str | None = None, client: httpx.Client | None = None):
        if "/" not in repo:
            raise ValueError("Use the form owner/name for --repo, for example anishonly121/northwind-stays")
        self.repo = repo
        token = token or os.environ.get("GITHUB_TOKEN", "")
        if not token and client is None:
            raise ValueError("Set GITHUB_TOKEN (a token that can create issues on the repo), or use --dry-run.")
        self.client = client or httpx.Client(
            base_url=API,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=30,
        )

    def open_issue_keys(self) -> dict[tuple[str, str], str]:
        """(StepID, build) -> URL for open issues this tool raised before."""
        keys: dict[tuple[str, str], str] = {}
        page = 1
        while True:
            r = self.client.get(
                f"/repos/{self.repo}/issues",
                params={"state": "open", "per_page": 100, "page": page},
            )
            r.raise_for_status()
            batch = r.json()
            for issue in batch:
                if "pull_request" in issue:
                    continue
                title, body = issue.get("title", ""), issue.get("body") or ""
                if title.startswith("[") and "]" in title:
                    step = title[1 : title.index("]")]
                    build = ""
                    for line in body.splitlines():
                        if line.startswith("**Build:**"):
                            build = line.replace("**Build:**", "").strip()
                            break
                    keys[(step, build)] = issue.get("html_url", "")
            if len(batch) < 100:
                return keys
            page += 1

    def create(self, d: DefectDraft) -> str:
        r = self.client.post(
            f"/repos/{self.repo}/issues",
            json={"title": d.title, "body": issue_body(d), "labels": ["uat", "bug"]},
        )
        r.raise_for_status()
        return r.json().get("html_url", "")


@dataclass
class Outcome:
    step_id: str
    action: str  # created, declined, duplicate, not ready, dry run
    detail: str = ""


def file_drafts(
    drafts: list[DefectDraft],
    approve: Callable[[DefectDraft], bool],
    issues: GitHubIssues | None = None,
) -> list[Outcome]:
    """Offer each ready draft to a person. With no `issues` client this is a dry run."""
    existing = issues.open_issue_keys() if issues else {}
    out: list[Outcome] = []
    for d in drafts:
        if d.readiness != Readiness.ready:
            out.append(Outcome(d.step_id, "not ready", "; ".join(d.questions)))
            continue
        key = (d.step_id, d.build or "unknown")
        if key in existing:
            out.append(Outcome(d.step_id, "duplicate", existing[key]))
            continue
        if not approve(d):
            out.append(Outcome(d.step_id, "declined", "Not created."))
            continue
        if issues is None:
            out.append(Outcome(d.step_id, "dry run", "Would be created."))
            continue
        out.append(Outcome(d.step_id, "created", issues.create(d)))
    return out
