import json

import httpx

from uat_assistant.github_issues import GitHubIssues, file_drafts, issue_body
from uat_assistant.models import Readiness
from uat_assistant.triage import triage


def _client(existing, created):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json=existing)
        created.append(json.loads(request.content))
        return httpx.Response(201, json={"html_url": f"https://github.com/o/r/issues/{len(created)}"})

    return httpx.Client(base_url="https://api.github.com", transport=httpx.MockTransport(handler))


def test_each_issue_needs_approval_and_duplicates_are_skipped(results, core):
    drafts = triage(results, core, build="1.1.0")
    existing = [{"title": "[NW13] old", "body": "**Build:** 1.1.0\n", "html_url": "https://github.com/o/r/issues/7"}]
    created = []
    issues = GitHubIssues("o/r", client=_client(existing, created))

    outcomes = file_drafts(drafts, approve=lambda d: d.step_id == "NW27", issues=issues)
    actions = {o.step_id: o.action for o in outcomes}
    assert actions == {"NW13": "duplicate", "NW20": "declined", "NW27": "created"}
    assert len(created) == 1 and created[0]["title"].startswith("[NW27]")
    assert created[0]["labels"] == ["uat", "bug"]


def test_drafts_that_are_not_ready_are_never_offered(results, core):
    drafts = triage(results, core, build="1.1.0")
    drafts[0] = drafts[0].model_copy(update={"readiness": Readiness.needs_info})
    offered = []
    file_drafts(drafts, approve=lambda d: offered.append(d.step_id) or False)
    assert "NW13" not in offered


def test_dry_run_creates_nothing(results, core):
    outcomes = file_drafts(triage(results, core, build="1.1.0"), approve=lambda d: True)
    assert {o.action for o in outcomes} == {"dry run"}


def test_body_has_steps_and_evidence(results, core):
    body = issue_body(triage(results, core, build="1.1.0")[2])
    assert "**Build:** 1.1.0" in body
    assert "1. Open https://" in body
    assert 'Received: "Total: S$555"' in body
