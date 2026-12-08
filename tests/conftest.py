from pathlib import Path

import pytest

from uat_assistant.loaders import load_release_notes, load_results_csv, load_sheet

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "northwind"


@pytest.fixture(scope="session")
def example() -> Path:
    return EXAMPLE


@pytest.fixture(scope="session")
def notes():
    return load_release_notes(EXAMPLE / "RELEASE_NOTES_1.1.0.md")


@pytest.fixture(scope="session")
def core():
    return load_sheet(EXAMPLE / "Northwind_Tests_Build_1.1.0.xlsx")


@pytest.fixture(scope="session")
def new_rows():
    return load_sheet(EXAMPLE / "Northwind_NewFeature_Rows_1.1.0.xlsx")


@pytest.fixture(scope="session")
def results():
    return load_results_csv(EXAMPLE / "results_sample_run.csv")


class FakeLLM:
    """Returns canned replies in order and records the prompts it was given."""

    def __init__(self, *replies: str):
        self.replies = list(replies)
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.replies.pop(0) if self.replies else ""
