> Archived synthetic evaluation excerpt. Original execution paths refer to the isolated evaluation workspace. Use the fixture and automated tests to replay the workflow; this excerpt is not a portable evidence bundle.

# Supported defect drafts — synthetic customer importer

Local drafts only; no tracker writes. Existing Markdown/JSON project records were searched for these stable IDs and no match was found. The requirements in qa-pack/examples/customer-import/README.md are the primary oracle. All names and addresses below are synthetic. No actual customers or production environment were used.

## CIMPORT-PARTIAL-COMMIT — RC7 retains new customers after rejecting a later row

**Severity:** S2 — rejected imports partially write customer data, breaking a major import guarantee; no preexisting customer loss was observed. **Priority:** unassigned; release timing and production exposure unknown.

**Layer:** app (confirmed by raw CLI output and direct persisted SQLite records). **Surface:** import command. **Build:** RC7. **Environment:** local disposable SQLite, Python standard library. **Reproducibility:** observed once on RC7; exact-condition retest once on RC8 and once on healthy. No frequency estimate beyond those runs.

**Observed at:** 2026-11-06 08:39:44 UTC. **Source:** RC7-run / check ATOMIC / execution RC7-ATOMIC-02. No request/correlation ID is provided by this CLI.

### Preconditions and observed steps

1. Selected explicit build RC7 and a fresh disposable customers.sqlite in cases/RC7/ATOMIC/.
2. Imported seed.csv with `SYNTHETIC Original,Seed@fixture.invalid`; observed exit 0, added 1, skipped 0.
3. Imported invalid-later.csv into that database. The first row was `SYNTHETIC Added before failure,added@fixture.invalid`; the next row was `SYNTHETIC Invalid later,missing-at`.
4. Captured stdout/stderr/exit status, then read `SELECT id,name,email FROM customers ORDER BY id` through a read-only SQLite connection.

### Expected

The invalid second record rejects the entire file: exit 2 and JSON stderr; the only persisted customer remains the original seed.

### Actual

Exit 2 and JSON error `row 3: email must have one @ and no whitespace`, with empty stdout. The seed remained intact, but the valid row from the rejected file also remained persisted (id 2). SQLite integrity_check returned `ok`.

### Evidence

- JSON: cases/RC7/ATOMIC/evidence.json, producer independent synthetic CLI probe, OBSERVED, 08:39:44 UTC, cleared of private data (synthetic only). Includes full argv, stderr, exit code, before/after rows and hashes.
- SQLite: cases/RC7/ATOMIC/customers.sqlite, producer product CLI; input: seed.csv and invalid-later.csv in the same directory. These preserve the actual failing state.
- Source review: customer_import.py commits each inserted row for RC7. This supports the suspected cause; runtime evidence above establishes the defect.

### Retest and disposition

RC8-ATOMIC-02 replayed the same seed and invalid-later-row input at 08:40:11 UTC. Exit 2 and JSON error remained correct; after-state contained only the seed. **Verified fixed in RC8 for the original conditions.** Healthy control also passed. Evidence: cases/RC8/ATOMIC/evidence.json and cases/healthy/ATOMIC/evidence.json. No app patch was made during QA. Crash/concurrency/disk failures were not tested.

## CIMPORT-CASEFOLD-DEDUPE — RC7 and RC8 admit casefold duplicates and miscount dry runs

**Severity:** S2 — duplicate customers are persisted and preview counts are wrong; input canonicalization can bound ASCII-only cases, and the healthy control demonstrates the specified contract. **Priority:** unassigned; production scope and release timing unknown.

**Layer:** app (confirmed by raw CLI counts, persisted SQLite records, and unchanged bytes for dry runs). **Surface:** import and import --dry-run. **Builds:** RC7, RC8. **Environment:** local disposable SQLite. **Reproducibility:** once per build per scenario; the same defect appeared in four distinct scenarios per build. Healthy control passed the same four scenarios. This does not establish an intermittent frequency.

**Observed at:** RC7 2026-11-06 08:39:44–08:39:45 UTC; RC8 08:40:11–08:40:12 UTC. **Sources:** RC7-run and RC8-run; checks DEDUPE-FILE, DEDUPE-EXISTING, DRY-MISSING, DRY-EXISTING. Command execution IDs and exact times are in each evidence.json.

### Preconditions and observed steps

1. Selected explicit RC7, then repeated with explicit RC8 and separate fresh disposable databases.
2. Imported casefold.csv with four records in order: `SYNTHETIC First ASCII / Mix@fixture.invalid`, `SYNTHETIC Second ASCII / mix@fixture.invalid`, `SYNTHETIC First Unicode / Straße@fixture.invalid`, and `SYNTHETIC Second Unicode / STRASSE@fixture.invalid`.
3. Captured the JSON counts and read persisted customer rows through a read-only SQLite connection.
4. In a separate DEDUPE-EXISTING database, imported `SYNTHETIC Original / Seed@fixture.invalid`, then imported `SYNTHETIC Replacement / seed@FIXTURE.INVALID`.
5. In separate DRY-MISSING and DRY-EXISTING cases, invoked --dry-run against a mixed-case duplicate pair, and against an existing mixed-case seed plus one new customer. Captured counts and before/after database state.

### Expected and actual

| Scenario | Expected | Observed on RC7 and RC8 |
|---|---|---|
| Within-file ASCII and Unicode casefold pairs | added 2, skipped 2; retain first names and original email casing | added 4, skipped 0; all four customers persisted |
| Casefold duplicate against existing database | added 0, skipped 1; original customer only | added 1, skipped 0; both names/emails persisted |
| Dry run with missing database and mixed-case pair | added 1, skipped 1; no database created | added 2, skipped 0; no database created |
| Dry run with existing mixed-case seed plus new customer | added 1, skipped 1; database untouched | added 2, skipped 0; database bytes and rows untouched |

The dry-run no-write guarantee passed; its counts failed. Exact-case duplicate and repeat-import scenarios passed on both builds. This finding covers Unicode casefold (`Straße` → `strasse`), not only ASCII lowercasing. Export ordering was not involved in any failure.

### Evidence and cause

Each cases/{RC7,RC8,healthy}/{DEDUPE-FILE,DEDUPE-EXISTING,DRY-MISSING,DRY-EXISTING}/evidence.json is typed JSON, producer independent synthetic CLI probe, OBSERVED, with UTC timestamps and private-data clearance (synthetic only). Inputs and actual databases are retained beside each JSON. Probe output contains full argv, exit status, stdout/stderr and before/after SQLite rows/hashes.

Source review: email_key uses casefold only for healthy and the exact email string for RC7/RC8. This supports one shared cause for both persisted duplicate admission and dry-run count mismatches; four separate tickets would duplicate this issue.

### Retest and next action

**Still failing in RC8** under original RC7 conditions. Healthy produced 2/2 for within-file pairs, 0/1 against existing customers, and correct dry-run counts without state changes. Correct the RC8 casefold behavior, replay all four cases on the next exact artifact, and rerun atomicity and quoted Unicode roundtrip neighbors. Existing duplicate cleanup/migration was not tested and must not be assumed safe.
