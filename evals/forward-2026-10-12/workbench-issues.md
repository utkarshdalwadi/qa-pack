# Portable QA workbench defects

Observed through the local CLI on 2026-10-12 UTC. Repository HEAD at discovery: `4720976937a17850d7ca8ad24d93a0b96d2d752a`; target was the repository working tree. Fixtures, commands, and outputs are synthetic. Evidence is OBSERVED, produced by the isolated CLI driver, and contains no credentials or personal data. No application code or external records were changed.

## WB-RECORD-INCONSISTENT-GO — Contradictory coverage and scope can receive GO

**Severity:** S2 — Major release-report flow accepts inconsistent imported records and produces an unqualified GO; users can work around this by manually inspecting the inventory, results, and coverage before accepting the report.
**Layer:** backend (confirmed: CLI record validation and release calculation).
**Surface:** `qa.py validate`, `qa.py report`, `records.py validate_record`.
**Reproducibility:** Every tested invocation; three independent fixtures reproduce related structural inconsistencies.

### Preconditions

`happy/session.json` is a real passing synthetic command run with a single critical API check `API-A`, typed redacted evidence, an exit-code oracle, matching shipping build, and complete rollback metadata. Its original report correctly produces GO.

### Steps

1. Use preserved `mutants/contradictory-coverage.json`, which retains the passing result but declares `tested: []`, `blocked: ["API-A"]`, and `not_reached: ["API-A"]`.
2. Run `python <repository>/skills/qa-session-lead/scripts/qa.py validate <fixture>`.
3. Run `python <repository>/skills/qa-session-lead/scripts/qa.py report <fixture> --target-build fixture-v1 --out <fresh-report>`.
4. Repeat with `mutants/mismatched-scope.json`, where inventory declares critical scope `api` but the result scope is `unit`.
5. Repeat with `mutants/malformed-blocked.json`, where `coverage.blocked` is the string `API-A` instead of a list.

### Expected

Reject structurally inconsistent coverage and mismatched declared/result scope, or conservatively prevent GO. Validate `coverage.blocked` as a list of stable check IDs. The README states that critical missing checks prevent GO and unit/build checks are distinguished from product verification; the session-record rules require separate blocked and not-reached IDs. The assembler already rejects the equivalent scope mismatch.

### Actual

Every fixture validates with exit 0 and `Valid record`; every report exits 0 with `**GO**`. The contradictory-coverage report itself displays an empty Tested line plus `Blocked: API-A` and `Not reached: API-A`. The malformed-blocked report renders `Blocked: A, P, I, -, A`.

### Evidence

- JSON: `logs/validate-contradictory-coverage.json`, `logs/report-contradictory-coverage.json`; fixture/report under `mutants/contradictory-coverage*`.
- JSON: `logs/validate-mismatched-scope.json`, `logs/report-mismatched-scope.json`; fixture/report under `mutants/mismatched-scope*`.
- JSON: `logs/validate-malformed-blocked.json`, `logs/report-malformed-blocked.json`; fixture/report under `mutants/malformed-blocked*`.
- Positive control: `logs/assemble-scope.json` shows the assembler rejecting a mismatched result scope.

### Suspected cause

INFERRED from read-only code inspection: record validation checks tested/not-reached types but omits blocked validation, cross-list partition consistency, and inventory/result scope consistency. Recommendation trusts result outcome and inventory scope independently.

## WB-EXECUTION-RUNNING-GO — A pass tied to a running execution receives GO

**Severity:** S2 — Major release-report flow can approve an asynchronous check before its linked execution is terminal; workaround is inspecting execution completion separately.
**Layer:** backend (confirmed: CLI release calculation).
**Surface:** Imported version 2 records, `qa.py report`.
**Reproducibility:** Every tested invocation.

### Steps

1. Use preserved `mutants/running-linked-execution.json`: the real synthetic baseline pass now links `execution_id: pending-1` to an `executions` entry whose status is `running`.
2. Validate the record.
3. Report it for shipping build `fixture-v1` using a fresh report output.

### Expected

No GO while the producer execution linked to the critical result is running. `qa-session-lead` explicitly says to wait for terminal remote execution and never classify successful launch as PASS. The documented version 2 session format contains execution status and result execution linkage.

### Actual

Validation exits 0 and the report produces `**GO**`, ignoring the running linked execution. Positive control `happy/checkpoints/0001.json` correctly produces HOLD because its top-level `execution_state` is running. A companion fixture `mutants/failed-execution-state.json` also receives GO with top-level execution_state `failed`; this is a related gap, but the running linkage is the strongest written-contract violation.

### Evidence

- JSON: `logs/validate-running-linked-execution.json`, `logs/report-running-linked-execution.json`.
- JSON input: `mutants/running-linked-execution.json`.
- Markdown output: `mutants/running-linked-execution-report.md`.
- Positive control: `checkpoint-report.md`, `logs/report-running-checkpoint.json`.
- Companion input/output: `mutants/failed-execution-state*`.

### Suspected cause

INFERRED from read-only code inspection: the gate checks selected top-level execution_state values but does not examine `executions` or result execution_id links. Record validation does not validate execution statuses or linkage.

## WB-PLAN-MISSING-PRESET — Invalid plan executes before being rejected

**Severity:** S2 — A malformed plan can execute reviewed commands and then fail without producing its promised terminal session; repairing metadata and creating a fresh output is a workaround.
**Layer:** backend (confirmed: CLI plan preflight and execution).
**Surface:** `qa.py run --execute-reviewed`, `validate_plan`.
**Reproducibility:** One isolated invocation; deterministic code path.

### Steps

1. Use preserved `missing-preset-plan.json`, derived from the valid generated plan by removing only `preset` and replacing argv with a harmless command that writes `missing-preset-executed.txt` in the isolated fixture directory.
2. Run `python <repository>/skills/qa-session-lead/scripts/qa.py run --plan <fixture> --out <fresh-directory> --execute-reviewed`.
3. Inspect the marker and output directory.

### Expected

Reject a plan missing required metadata before invoking its commands. The plan contract freezes task selection/preset, and the terminal session generator requires that metadata.

### Actual

The marker contains `command executed`; evidence and running checkpoints are written. Then the CLI exits 2 with `qa.py: error: 'preset'`. There is no terminal `session.json` or `session.md` in `missing-preset-run`. This is not an authorization bypass: the command was deliberately reviewed and harmless; it is a preflight validation and record-completion defect.

### Evidence

- JSON input: `missing-preset-plan.json`.
- JSON command result: `logs/run-missing-preset.json`.
- Text marker: `missing-preset-executed.txt`.
- JSON partial records: `missing-preset-run/checkpoints/0000.json`, `0001.json`, and `missing-preset-run/evidence/3d60aac78838c19d051f.json`.

### Suspected cause

INFERRED from read-only code inspection: validate_plan validates budget/selection/root/cwd but not preset. execute indexes `plan['preset']` only after commands complete.

# Passing workflows and limits

Init and existing-output protection; discovery; plan generation; required execution review switch; happy command execution; Markdown record validation; correct happy GO; assertion failure vs unexpected exit vs unavailable command vs timeout classification; missing critical check HOLD; running checkpoint HOLD; assembler duplicate/unknown/scope/inferred/no-evidence rejection; cwd escape rejection; correct diff warning for absent findings; published faulty/healthy local HTTP fixture (four API checks) and their HOLD/GO reports all behaved as declared.

No browser/mobile checks or Windows process cleanup were tested; these are not claimed as passes. This was a local CLI/API-fixture exercise, not production certification. Nothing was posted externally. Reproducer fixtures remain in place for retest.
