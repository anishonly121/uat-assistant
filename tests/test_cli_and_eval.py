import json

import pytest
from conftest import FakeLLM

from uat_assistant.cli import main
from uat_assistant.evaluate import evaluate
from uat_assistant.llm import LLMError, ask_json, extract_json
from pydantic import TypeAdapter


def test_scorecard_is_all_correct(example):
    scores = evaluate(example)
    assert all(s.ok for s in scores), [s.misses for s in scores if not s.ok]


def test_cli_eval_and_triage(example, tmp_path, capsys):
    assert main(["eval", "--example", str(example)]) == 0
    out = tmp_path / "drafts.json"
    code = main([
        "triage", "--sheet", str(example / "Northwind_Tests_Build_1.1.0.xlsx"),
        "--results", str(example / "results_sample_run.csv"), "--build", "1.1.0", "-o", str(out),
    ])
    assert code == 0
    assert [d["step_id"] for d in json.loads(out.read_text())] == ["NW13", "NW20", "NW27"]


def test_cli_file_without_repo_or_dry_run_is_refused(tmp_path):
    p = tmp_path / "d.json"
    p.write_text("[]")
    assert main(["file", str(p)]) == 2


def test_llm_flag_without_key_gives_a_clear_error(example, monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    code = main(["coverage", "--notes", str(example / "RELEASE_NOTES_1.1.0.md"),
                 "--sheet", str(example / "Northwind_Tests_Build_1.1.0.xlsx"), "--llm"])
    assert code == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err


def test_extract_json_handles_code_fences():
    assert extract_json('Sure:\n```json\n[{"a": 1}]\n```') == [{"a": 1}]


def test_ask_json_retries_once_then_gives_up():
    schema = TypeAdapter(list[int])
    llm = FakeLLM("not json", "[1, 2]")
    assert ask_json(llm, "q", schema) == [1, 2]
    assert "could not be used" in llm.prompts[1]
    with pytest.raises(LLMError):
        ask_json(FakeLLM("x", "y"), "q", schema)
