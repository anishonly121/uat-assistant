"""Data shapes shared by every step. Pydantic checks them, including anything an LLM returns."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class TestCase(BaseModel):
    """One row of a UAT test sheet."""

    __test__ = False  # stop pytest treating this class as a test

    step_id: str
    feature: str
    what_to_do: str
    expected_result: str
    test_data: str = ""
    impact: int | None = None
    likelihood: int | None = None
    risk_score: int | None = None
    smoke: bool = False
    status: str = "Not run"
    notes: str = ""
    sheet: str = ""

    @property
    def text(self) -> str:
        return f"{self.feature}. {self.what_to_do} {self.expected_result}"


class RunResult(BaseModel):
    """One test outcome, from an automated run (results.csv) or a tester's sheet."""

    step_id: str
    feature: str = ""
    status: str
    message: str = ""
    duration_seconds: float | None = None
    run_date: str = ""
    build: str = ""
    source: str = "automated"

    @property
    def failed(self) -> bool:
        return self.status.strip().lower() in {"fail", "failed"}


class Requirement(BaseModel):
    """One testable line from the release notes."""

    id: str
    section: str
    text: str
    feature_term: str = ""
    key_terms: list[str] = Field(default_factory=list)
    testable: bool = True


class Coverage(str, Enum):
    covered = "covered"
    partly = "partly covered"
    not_covered = "not covered"
    needs_decision = "needs a decision"


class CoverageItem(BaseModel):
    requirement: Requirement
    status: Coverage
    tests: list[str] = Field(default_factory=list)
    reason: str
    suggested_test: str = ""


class Readiness(str, Enum):
    ready = "ready"
    needs_info = "needs info"
    rerun = "rerun first"


class DefectDraft(BaseModel):
    """A bug written the same way every time, ready for a person to approve."""

    step_id: str
    build: str
    title: str
    severity: str
    priority: int = Field(ge=1, le=4)
    feature: str
    environment: str
    steps: list[str]
    expected: str
    actual: str
    evidence: str = ""
    readiness: Readiness
    questions: list[str] = Field(default_factory=list)
    clarifications: dict[str, str] = Field(default_factory=dict)
    source: str = "automated"
    drafted_by: str = "rules"
