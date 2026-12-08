import json

from conftest import FakeLLM

from uat_assistant.coverage import check_coverage, check_coverage_llm, words
from uat_assistant.models import Coverage


def test_new_feature_is_flagged_before_rows_exist(notes, core):
    items = check_coverage(notes, core)
    statuses = [i.status for i in items]
    assert statuses[:7] == [Coverage.not_covered] * 7
    assert statuses[7] == Coverage.needs_decision
    assert all(i.suggested_test for i in items[:7])


def test_new_rows_close_the_gaps(notes, core, new_rows):
    items = {i.requirement.id: i for i in check_coverage(notes, core + new_rows)}
    assert items["REQ-02"].status == Coverage.covered and "NW35" in items["REQ-02"].tests
    assert items["REQ-04"].tests == ["NW38"]
    # Only property type is combined with the new filter, not price, stars or amenities.
    assert items["REQ-03"].status == Coverage.partly


def test_words_ignores_urls_and_stems():
    w = words("Open https://x.test/v2/results.html?city=Tokyo. The checkbox is unticked.")
    assert "tokyo" not in w and "untick" in w and "checkbox" in w


def test_llm_answer_is_used_and_bad_ids_dropped(notes, core, new_rows):
    reply = json.dumps([
        {"requirement_id": "REQ-03", "status": "partly covered", "tests": ["NW38", "NW99"],
         "reason": "Only property type is combined.", "suggested_test": "Combine with Pool."},
    ])
    items = {i.requirement.id: i for i in check_coverage_llm(notes, core + new_rows, FakeLLM(reply))}
    assert items["REQ-03"].tests == ["NW38"]  # NW99 does not exist, so it is dropped
    assert items["REQ-03"].reason == "Only property type is combined."
    # Requirements the LLM skipped fall back to the rules answer.
    assert items["REQ-01"].status == Coverage.covered


def test_llm_garbage_falls_back_to_rules(notes, core):
    items = check_coverage_llm(notes, core, FakeLLM("no idea", "still no idea"))
    assert [i.status for i in items] == [i.status for i in check_coverage(notes, core)]
