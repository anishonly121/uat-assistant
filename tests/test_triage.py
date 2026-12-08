import json

from conftest import FakeLLM

from uat_assistant.loaders import load_sheet, results_from_sheet
from uat_assistant.models import Readiness, RunResult
from uat_assistant.triage import (
    Q_ACTUAL,
    apply_answers,
    clarify,
    improve_wording,
    parse_failure,
    split_steps,
    triage,
)


def test_only_failures_from_the_chosen_build(results, core):
    assert [d.step_id for d in triage(results, core, build="1.1.0")] == ["NW13", "NW20", "NW27"]
    assert triage(results, core, build="1.0.0") == []


def test_automated_drafts_are_ready(results, core):
    drafts = {d.step_id: d for d in triage(results, core, build="1.1.0")}
    nw27 = drafts["NW27"]
    assert nw27.readiness == Readiness.ready
    assert '"Total: S$555"' in nw27.title
    assert nw27.severity == "2 - High"  # booking totals are money
    assert nw27.priority == 1  # risk score 9
    assert nw27.steps[2] == "On the details page, click the Book now button"
    assert drafts["NW20"].title.endswith("Pool is checked, expected not checked")


def test_parse_failure():
    assert parse_failure('Text did not match. Expected: "3". Received: "2".') == ('"3"', '"2"')
    assert parse_failure("Timed out") == ("", "")


def test_split_steps_keeps_urls_whole():
    steps = split_steps(
        "Open https://x.test/v2/a.html?q=1. Tick the Pool checkbox, then click the Apply filters button."
    )
    assert steps == ["Open https://x.test/v2/a.html?q=1", "Tick the Pool checkbox", "Click the Apply filters button"]


def test_run_problems_are_not_raised_as_bugs(core):
    r = RunResult(step_id="NW01", status="Fail", build="1.1.0",
                  message="Could not open the page: net::ERR_NAME_NOT_RESOLVED")
    (d,) = triage([r], core)
    assert d.readiness == Readiness.rerun


def test_vague_manual_notes_need_info(example, core):
    manual = results_from_sheet(load_sheet(example / "Manual_Run_Build_1.1.0.xlsx"))
    drafts = {d.step_id: d for d in triage(manual, core)}
    assert drafts["NW13"].readiness == Readiness.ready
    assert drafts["NW20"].readiness == Readiness.needs_info
    assert Q_ACTUAL in drafts["NW20"].questions


def test_answers_are_kept_separately(example, core):
    manual = results_from_sheet(load_sheet(example / "Manual_Run_Build_1.1.0.xlsx"))
    nw20 = next(d for d in triage(manual, core) if d.step_id == "NW20")
    fixed = apply_answers(nw20, {Q_ACTUAL: "Pool is still ticked after Clear filters."})
    assert fixed.readiness == Readiness.ready
    assert fixed.actual == "Pool is still ticked after Clear filters."
    assert fixed.evidence == "Fail"  # the tester's original note is untouched
    assert nw20.readiness == Readiness.needs_info  # and so is the original draft


def test_clarify_asks_one_question_at_a_time(example, core):
    manual = results_from_sheet(load_sheet(example / "Manual_Run_Build_1.1.0.xlsx"))
    asked = []

    def ask(q):
        asked.append(q)
        return "Total shows S$555" if Q_ACTUAL in q else ""

    out = clarify(triage(manual, core), ask)
    assert len(asked) == 6  # 3 questions each for NW20 and NW27, none for NW13
    assert all(d.readiness == Readiness.ready for d in out)


def test_llm_wording_cannot_change_readiness(results, core):
    reply = json.dumps([
        {"step_id": "NW27", "title": "[NW27] Booking total ignores number of rooms",
         "severity": "2 - High", "severity_reason": "Wrong price."},
        {"step_id": "NW13", "title": "Missing step id prefix", "severity": "1 - Critical"},
    ])
    drafts = improve_wording(triage(results, core, build="1.1.0"), FakeLLM(reply))
    by_id = {d.step_id: d for d in drafts}
    assert by_id["NW27"].title == "[NW27] Booking total ignores number of rooms"
    assert by_id["NW27"].drafted_by == "llm"
    assert by_id["NW13"].drafted_by == "rules"  # a reply that breaks the format is ignored
    assert all(d.readiness == Readiness.ready for d in drafts)
