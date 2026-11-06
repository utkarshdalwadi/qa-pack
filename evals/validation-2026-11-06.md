# Validation — 6 November 2026

## Method and scope

Four fresh panels examined product usefulness, runtime reliability, QA methodology and adoption. Implementation followed their prioritized findings. Separate agents then tested the integrated CLI and an unfamiliar CSV-to-SQLite product fixture. They received task-local skills, requirements and source, without the author's expected defect list. Neither exercise changed application code or posted externally.

The repeatable Python suite now contains **66 tests**. It covers the previous record/lifecycle cases plus wrong-source identity, missing provenance, dangling execution IDs, SIGTERM cleanup, critical-first order, bounded diagnostic collection, immutable mixed-session continuation, changed-oracle comparison, placeholder rejection, report evidence rebasing and CSV-import fixture controls.

```bash
python -m unittest discover -s tests -v
```

## Independent integration exercise

- Faulty HTTP run: 3 PASS / 1 FAIL; exit 1. Sanitized JSON records expected and actual response equality and stored order/key cardinality.
- Healthy HTTP run: 4 PASS; validated session and GO for the declared fixture checks.
- Command + synthetic host-observation continuation: completed command results retained; blocked placeholder replaced; source record and history preserved; no actual browser coverage claimed.
- Reassembled/relocated records retained inspectable evidence. Wrong source build and completed-result replacement were rejected; wrong shipping build produced HOLD.
- The agent found an S3 defect: reports written outside their source session directory displayed wrong relative evidence paths. After the fix, all **25 references** across the original three report locations resolved; original failing outputs were preserved.

See [integration summary](forward-2026-11-06/integration-summary.md) and [independent report-path retest](forward-2026-11-06/report-path-retest.md).

## Transfer exercise: CSV-to-SQLite importer

The agent executed **117 product CLI invocations**, with before/after SQLite state and synthetic datasets, across 12 declared scenarios per build. Existing repository tests were not treated as product evidence.

| Snapshot | PASS | FAIL | Conclusion |
|---|---:|---:|---|
| RC7 | 7 | 5 | Partial commit on invalid later row and casefold deduplication failures reproduced |
| RC8 | 8 | 4 | Original atomicity failure verified fixed; deduplication issue remains, so HOLD |
| Healthy control | 12 | 0 | Declared scenarios passed; recovery/owner not supplied, so no unconditional release clearance |

The agent consolidated manifestations into **two supported S2 defects**. It compared Unicode CSV content without inventing an export-order requirement, preserved the old failing evidence and did not mistake the healthy control for an RC8 fix. Three session records validated and 225 retained artifacts matched their hashes in the isolated workspace.

Preserved excerpts: [handoff](forward-2026-11-06/importer-handoff.md), [defect drafts](forward-2026-11-06/importer-issues.md), [RC7 atomicity evidence](forward-2026-11-06/rc7-atomic.json), [RC8 atomicity retest](forward-2026-11-06/rc8-atomic-retest.json), [remaining deduplication evidence](forward-2026-11-06/rc8-deduplication.json). These excerpts retain original workspace references; the full working directory is not bundled into the repository.

## Limits

These are qualitative synthetic transfer and workflow exercises, not controlled staffing or reliability studies. No current browser/device fleet, production application, specialist assessment or reduction in human testing effort was measured. No baseline-versus-enabled model comparison was run. The integration exercise's host observation was synthetic. The environment briefly disconnected during verification; interrupted calls were not counted as successful checks, and execution resumed after recovery.

Historical [October validation](validation-2026-10-12.md) and the August evaluation summary describe earlier revisions. Use the [current product decisions](../docs/product-review-2026-11-06.md) for scope and deferred work.
