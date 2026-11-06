> Archived synthetic evaluation excerpt. Original execution paths refer to the isolated evaluation workspace. Use the fixture and automated tests to replay the workflow; this excerpt is not a portable evidence bundle.

# Local CLI integration QA

Mode: DRIVEN. Target: QA Pack working tree based on cae2a5fbb09d3d53b44b8e0021210fc769453061, with uncommitted changes. Environment: local Python CLI, isolated loopback HTTP fixture, synthetic data. Scope: docs/usage.md command diagnostics, mixed-session continuation, reference relocation, identity/replacement protection, reports.

## Findings

CLI-REPORT-EVIDENCE-PATHS (S3) was reproduced: reports written outside the source session directory listed evidence paths relative to the session directory. The failure prevented direct evidence lookup from those reports. Original report files and exact path-resolution failures remain preserved.

After the report display-rebasing change, the same three source/output directory combinations passed in fresh files: 8/8 fault-report refs, 8/8 healthy-report refs, and 9/9 relocated-archive report refs resolve from the report directory. Original gate outcomes remain HOLD/GO/GO. No unresolved product failure was observed in the exercised scope.

## Working paths observed

| Path | Evidence |
|---|---|
| Fault command diagnostics | Fault run exits 1; 3 declared API checks pass and API-IDEMPOTENCY fails. Diagnostic snapshot says expected same response ID / 1 stored order / 1 key mapping; actual differs at response ID and 2 stored orders. All 8 refs exist. |
| Healthy normal workflow | Plan, run, validate and report succeed; 4 declared API checks pass; scoped GO. |
| Mixed continuation | Command run completes with 4 PASS and 1 BLOCKED, exits 2. Synthetic host-tool observation fills only the blocked placeholder; command evidence bytes remain identical; blocked history retained. Validation and report succeed. |
| Moved output | Re-assemble into moved/deeper/session.json retains all 9 inspectable evidence refs and one history entry. Copying source/evidence/session directories together into relocated-archive preserves inspectability and scoped GO. |
| Completed-result protection | API-HEALTH replacement rejects with exit 2 and explicit separate-retest instruction. No output record created. |
| Wrong-build protection | Incoming observation with wrong-build rejects with exit 2; wrong target shipping-build report emits HOLD. |
| Report path retest | Exact original failures replayed into new output files; all 25 displayed refs resolve. |

## Failure reproduction usefulness

The saved plan plus diagnostic snapshot is useful: exact command argv, configured fixture fault, expected and actual cardinality, outcome and assertion are preserved. The generic result-row reason alone does not explain the product failure, but the diagnostic does. With the report path fix, the evidence can be located from a report saved outside its source session directory.

## Limits and cleanup

HOST-SYNTHETIC is deliberately synthetic and labeled as such in inventory, observation reason and evidence. It exercises assembly only. No browser coverage is claimed. These runs do not establish production, mobile, accessibility or comprehensive security readiness. HTTP fixture services shut down and discard in-memory data after each check. All generated artifacts remain under this integration directory; no product code or external records were modified by this QA exercise. The initial environment transport outage recovered before executable checks; it is not counted as a product defect.

Primary evidence: transcript.json, verified-summary.json, report-evidence-path-checks.json, report-path-retest.json, issue-CLI-REPORT-EVIDENCE-PATHS.md and its separate retest note.
