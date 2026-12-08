# UAT Assistant

[![CI](https://github.com/anishonly121/uat-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/anishonly121/uat-assistant/actions/workflows/ci.yml)

A command line tool that helps with user acceptance testing (UAT) around a release. It does three things:

1. **Coverage check.** Reads the release notes and the UAT test sheet, and tells you which new features have no test yet.
2. **Bug drafts.** Turns failed tests into bug reports that all follow the same format. If a tester only wrote "Fail", it asks them what they saw before anything gets raised.
3. **Approved filing.** Raises the ready drafts as GitHub issues, but only after a person types `y` for each one.

I built this after my team's entry in an internal AI hackathon during my internship, where we built UAT agents in Microsoft Copilot Studio. The feedback we got was that we had no measured results. So this version is my own: it's written in Python, runs on fictional data, and checks its answers against a known answer key every time it runs.

## Try it in 2 minutes

```bash
git clone https://github.com/anishonly121/uat-assistant
cd uat-assistant
python -m venv .venv
.venv\Scripts\activate          # Windows. On Mac/Linux: source .venv/bin/activate
pip install -e ".[dev]"

uat eval                        # scores the tool against the answer key
pytest -q                       # 31 unit tests
```

No API key is needed. By default every step runs on plain rules, and `--llm` is optional.

## The example: Northwind Stays

[Northwind Stays](https://github.com/anishonly121/northwind-stays) is a fictional hotel booking site I made as a safe test target. It has two builds:

- **1.0.0** is the baseline.
- **1.1.0** adds a Free cancellation filter and badge, and also has three bugs I planted on purpose. They're written down in its answer key.

`examples/northwind/` holds:

| File | What it is |
|---|---|
| `RELEASE_NOTES_1.1.0.md` | Release notes for 1.1.0 |
| `Northwind_Tests_Build_1.1.0.xlsx` | The regression test sheet, 34 rows. It has nothing for the new feature. |
| `Northwind_NewFeature_Rows_1.1.0.xlsx` | 4 rows added later for the new feature |
| `results_sample_run.csv` | A real Playwright run of the site's sample suite (15 tests, 8 Dec 2026) |
| `Manual_Run_Build_1.1.0.xlsx` | The same sheet filled in by a made-up tester, with some vague notes like "Fail" |
| `expected.json` | The correct answers, taken from the site's answer key |

## Results

`uat eval` output (also run in CI on every push):

| Check | Result |
|---|---|
| Coverage before the new rows were added (7 untested lines + 1 not testable) | 8/8 |
| Coverage after the new rows were added | 8/8 |
| Failed rows drafted as bugs, build 1.1.0 (the 3 planted bugs) | 3/3, no false alarms |
| Failed rows drafted as bugs, build 1.0.0 | none expected, none found |
| Manual run: vague notes sent back to the tester instead of raised | 3/3 |

Be careful reading this. Northwind is small, and I tuned the rules on this one example, so 8/8 here doesn't mean 8/8 on a real project. What it does show is that the checks run every time, and if I break something, CI goes red.

## How it works

```mermaid
flowchart LR
    RN[Release notes .md] --> COV[uat coverage]
    TS[Test sheet .xlsx] --> COV
    COV --> GAPS[Untested lines + suggested rows]

    RES[results.csv or tester's sheet] --> TRI[uat triage]
    TS --> TRI
    TRI --> READY{Ready?}
    READY -- needs info --> ASK[Ask tester one question at a time]
    ASK --> TRI
    READY -- ready --> FILE[uat file]
    FILE --> OK{Person types y?}
    OK -- yes --> GH[GitHub issue]
    OK -- no --> SKIP[Nothing created]
```

### Coverage (`uat coverage`)

- Each bullet under "What's new" or "Improvements" in the release notes becomes a requirement. Sections like "Unchanged in this release" are skipped.
- A test row only counts if it names the feature (for example "Free cancellation"). Key terms in bold (like **Clear filters**) and word overlap then decide whether a requirement is covered, partly covered or not covered.
- Words that show up in most rows ("click", "page") are ignored, and rarer words count for more.
- A line like "Performance improvements" can't be checked on screen, so it's marked **needs a decision** rather than ignored.

### Bug drafts (`uat triage`)

- Takes failed rows from an automated `results.csv`, or from a tester's filled-in sheet.
- Builds each draft from the sheet row: numbered steps, expected result, actual result, build and evidence.
- Severity comes from the sheet's Impact column. It goes up a level if a smoke test failed, and is at least High for bookings, payments and log in. Priority comes from the RiskScore.
- **Readiness is decided by code, not by the LLM:**
  - **ready:** there's a clear actual result and a known build.
  - **needs info:** the tester's note is vague, so the tool lists questions. With `--interactive` it asks them one at a time. The answers are saved separately, so the tester's original note is never changed.
  - **rerun first:** the test itself didn't run (site down, timeout), so it isn't a bug yet.

### Filing (`uat file`)

- Only **ready** drafts are offered.
- Each one shows its title, expected and actual, then waits for `y`. There's deliberately no flag to skip this.
- It skips a draft if an open issue for the same test and build already exists.
- It only ever creates issues. It never edits, closes or deletes anything.
- `--dry-run` shows the full issue text without touching GitHub.

### Optional LLM mode (`--llm`)

- With `ANTHROPIC_API_KEY` set, `--llm` asks a Claude model to judge coverage and write clearer bug titles.
- Every reply is checked against a Pydantic schema. If a reply is broken, it asks once more, then falls back to the rules.
- The LLM can't change readiness, steps or evidence, and any test IDs it makes up are dropped.
- The model defaults to `claude-haiku-5-5`. You can change it with `--model` or `UAT_MODEL`.

## Commands

```bash
# 1. Which release-note lines have no test?
uat coverage --notes examples/northwind/RELEASE_NOTES_1.1.0.md \
             --sheet examples/northwind/Northwind_Tests_Build_1.1.0.xlsx

# 2. Draft bugs from an automated run
uat triage --sheet examples/northwind/Northwind_Tests_Build_1.1.0.xlsx \
           --results examples/northwind/results_sample_run.csv --build 1.1.0 \
           -o drafts.json --md drafts.md

#    ...or from a tester's sheet, asking them about vague notes
uat triage --sheet examples/northwind/Northwind_Tests_Build_1.1.0.xlsx \
           --manual examples/northwind/Manual_Run_Build_1.1.0.xlsx --interactive -o drafts.json

# 3. Preview, then raise approved issues (needs GITHUB_TOKEN)
uat file drafts.json --dry-run
uat file drafts.json --repo your-name/your-repo

# One-page status summary
uat coverage ... --json coverage.json
uat report --results examples/northwind/results_sample_run.csv --drafts drafts.json --coverage coverage.json
```

Sample output from these commands is in [`sample-output/`](sample-output/).

## Project layout

```
src/uat_assistant/
  loaders.py        read .xlsx sheets, results.csv, release notes
  coverage.py       requirement vs test row matching (rules + optional LLM)
  triage.py         bug drafts, severity, readiness, tester questions
  github_issues.py  approval loop, duplicate check, issue creation
  llm.py            Anthropic client, JSON extraction, schema check with one retry
  report.py         Markdown output
  evaluate.py       scorecard against expected.json
  cli.py            the `uat` command
tests/              31 pytest tests (GitHub API and LLM are faked, no network)
examples/northwind/ example inputs and the answer key
```

## What I'd do next

- Run `--llm` mode on a bigger set of release notes and compare it with the rules on the same scorecard.
- Add Jira and Azure DevOps as places to file bugs, next to GitHub.
- Have the coverage check write its suggested rows straight into the sheet format, so they can go into the Playwright runner in the Northwind repo.

## License

MIT
