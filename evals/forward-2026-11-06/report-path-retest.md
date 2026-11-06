> Archived synthetic evaluation excerpt. Original execution paths refer to the isolated evaluation workspace. Use the fixture and automated tests to replay the workflow; this excerpt is not a portable evidence bundle.

# CLI-REPORT-EVIDENCE-PATHS retest

**Outcome:** PASS under the original conditions after the report display rebasing change.

The exact three failing source-session/report-directory combinations were replayed into new report files. All eight local refs in fault-report-retest.md, all eight in healthy-report-retest.md, and all nine in relocated-archive/release-retest.md resolve relative to their containing report directories. The fault report retains HOLD and both healthy reports retain GO for their declared synthetic inventory. Original failure outputs remain untouched. See report-path-retest.json for argv, exit codes and every displayed reference.
