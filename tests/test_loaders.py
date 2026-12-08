from openpyxl import Workbook

from uat_assistant.loaders import (
    build_from_text,
    feature_term,
    load_sheet,
    results_from_sheet,
)


def test_sheet_rows_load(core, new_rows):
    assert len(core) == 34
    assert [c.step_id for c in new_rows] == ["NW35", "NW36", "NW37", "NW38"]
    nw01 = core[0]
    assert nw01.smoke and nw01.impact == 3 and nw01.risk_score == 9


def test_results_csv(results):
    assert len(results) == 15
    failed = [r.step_id for r in results if r.failed]
    assert failed == ["NW13", "NW20", "NW27"]
    assert {r.build for r in results} == {"1.0.0", "1.1.0"}


def test_release_notes_skip_unchanged_sections(notes):
    assert len(notes) == 8
    assert all("Unchanged" not in r.section for r in notes)
    assert notes[0].feature_term == "Free cancellation"
    assert notes[0].key_terms == ["Cancellation"]
    assert notes[-1].testable is False  # "Performance improvements ..."


def test_feature_term_drops_generic_tail():
    assert feature_term("Free cancellation filter") == "Free cancellation"
    assert feature_term("Free cancellation badge") == "Free cancellation"
    assert feature_term("Visitor registration") == "Visitor registration"


def test_build_from_url():
    assert build_from_text("Open https://x.test/app/v2/results.html?as=tester") == "v2"
    assert build_from_text("Open the app") == ""


def test_missing_columns_are_reported(tmp_path):
    wb = Workbook()
    wb.active.title = "Tests"
    wb.active.append(["StepID", "Feature"])
    path = tmp_path / "bad.xlsx"
    wb.save(path)
    try:
        load_sheet(path)
    except ValueError as e:
        assert "what_to_do" in str(e)
    else:
        raise AssertionError("expected a ValueError")


def test_manual_sheet_to_results(example):
    cases = load_sheet(example / "Manual_Run_Build_1.1.0.xlsx")
    res = results_from_sheet(cases)
    assert {r.step_id for r in res if r.failed} == {"NW13", "NW20", "NW27"}
    assert all(r.source == "manual" and r.build == "v2" for r in res)
    assert "NW33" not in {r.step_id for r in res}  # Not run rows are left out
