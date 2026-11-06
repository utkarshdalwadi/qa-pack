> Archived synthetic evaluation excerpt. Original execution paths refer to the isolated evaluation workspace. Use the fixture and automated tests to replay the workflow; this excerpt is not a portable evidence bundle.

# Release handoff — RC8

**HOLD for the declared importer contract:** RC8 fixes the observed RC7 partial commit, but still persists casefold duplicates and reports incorrect prospective dry-run counts. This is an evidence-based recommendation for the synthetic fixture, not permission to release. No production destination, rollout shape or release decision owner was supplied.

DRIVEN local pass on 2026-11-06 UTC. Twelve declared CLI scenarios per build; 39 actual product CLI invocations per build (117 total). Independent synthetic input, raw output capture and persisted SQLite reads supplied the evidence. Repository evaluation tests were not run or used as product evidence. Source SHA-256: `eb78bfdbafbad3111b0cd112715547a99365d41aedc64d7f8a16d8594b917687`. All builds are explicit selectors in the same captured source file.

| Build / exact session | PASS | FAIL | BLOCKED | INCONCLUSIVE | Declared not reached | Call |
|---|---:|---:|---:|---:|---:|---|
| RC7 / .qa/sessions/2026-11-06-RC7.md | 7 | 5 | 0 | 0 | 0 | HOLD |
| RC8 / .qa/sessions/2026-11-06-RC8.md | 8 | 4 | 0 | 0 | 0 | HOLD |
| healthy / .qa/sessions/2026-11-06-healthy.md | 12 | 0 | 0 | 0 | 0 | Control passed; tool gate CONDITIONAL GO due unrehearsed rollback/unassigned owner |

The unchanged declared inventory and explicit original-condition replay establish the atomicity improvement. The four remaining failing checks are manifestations of one deduplication defect, not four independent defects. Both issue drafts are S2; no S1, preexisting-row loss or database corruption was observed.

## Verified working

RC8 rejected an invalid later row without persisting that file's prior valid row and preserved its seed customer. BOM input, Unicode, commas, quotes, embedded LF/CRLF and surrounding name whitespace roundtripped through actual import → export → import; exported content was compared as a multiset with no row-order assertion. Exact-email duplicates and repeat imports retained first customer data. Invalid headers, widths, names, email forms, malformed quotes, invalid UTF-8 and empty files returned exit 2 with JSON stderr. Header-only import and empty export succeeded. Missing input/path, corrupt SQLite, missing export database and same-path export error handling were checked. Dry runs left existing database bytes/rows unchanged and did not create missing databases, including invalid dry runs.

## Findings and concrete unblock

| Finding / evidence | Impact | Action | Exit criterion | Owner |
|---|---|---|---|---|
| CIMPORT-CASEFOLD-DEDUPE; RC8 DEDUPE-FILE, DEDUPE-EXISTING, DRY-MISSING, DRY-EXISTING evidence JSON | Duplicate customers and incorrect preview counts | Correct dedupe, replay four original cases on exact next artifact | Unicode casefold first-customer retention; counts 2/2, 0/1, 1/1, 1/1 respectively; no dry writes; atomicity and roundtrip neighbors also pass | Unassigned product maintainer |
| CIMPORT-PARTIAL-COMMIT; RC7 vs RC8 ATOMIC evidence | RC7 partially writes rejected files | Keep RC7 out of release consideration; retain RC8 regression | Original invalid-later-row case continues to preserve only seed customer | Unassigned release owner |
| Actual rollout/recovery controls unknown; context.json and healthy-gate.md | Operational recovery and accepted residual scope cannot be assessed | Supply release target/owner; rehearse backup/restore on disposable state | Exact artifact/destination declared, owner accepts scope, recovery preserves known customers | Unassigned release owner |

## Unknowns and exclusions

No attempted checks were blocked or inconclusive. The bounded inventory does not cover concurrency, process termination/crash, disk full/read-only permissions, hardlink export aliases, large files/performance, source packaging, migration/deduplication cleanup, backup/restore or operational rollout. No browser/mobile/accessibility/security specialist work was performed; this is a local CLI fixture with no network or user-account surface. Controls passing on healthy do not prove RC8 fixed. The fixture labels are not production release artifacts.

## Rollback and watch proposal

Owner and mechanism are unassigned/unverified, so this is a proposal rather than an accepted control. Trigger: any unexpected persisted row after a rejected import, any newly written duplicate Unicode casefold email, or any dry-run file/byte change during the first validation batch. Stop further imports immediately after the first occurrence; preserve affected databases and inputs. Restore a pre-import database backup only after recovery is rehearsed and a decision owner authorizes it. Merely changing the build selector does not remove duplicate or partial-import rows already written. Data reversibility is unknown beyond disposable test evidence. Watch rows_added/rows_skipped against actual unique casefold keys and compare persisted state after each error until the corrected build passes.

## Record integrity and resume

All three final JSON-frontmatter session records passed qa.py validate; qa.py report produced RC7-gate.md, RC8-gate.md and healthy-gate.md. structural-checks.json records these validation commands. session-diff.md retains the tool comparison; it does not itself prove the fix. artifacts.json records typed paths and SHA-256 hashes for inputs, outputs, databases and evidence. Full defect reproduction and per-scenario timestamps are in issue-drafts.md and cases/. Completed command metadata is retained in RC7-run, RC8-run and healthy-run. profiles/plans plus probe.py form the reusable checkpoint.

All subprocesses/connections completed. Synthetic databases/CSVs are deliberately retained for review. No service was started, no external action taken and no application code edited. To resume, use a new output root/build directory (probe.py refuses to overwrite a case), review commands, then replay the four failing dedupe checks first. Do not re-execute into these immutable evidence directories.
