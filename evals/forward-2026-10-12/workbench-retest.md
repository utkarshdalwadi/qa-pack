# Portable workbench defect retest

DRIVEN mode, local isolated synthetic data, 2026-10-12 UTC. Replayed the original preserved JSON inputs unchanged against the current repository scripts. All 9 replay/regression assertions passed, grouped into 4 stable session checks. No remaining or new defect was observed within this scope.

| Stable issue | Retest result | Observed behavior |
|---|---|---|
| WB-RECORD-INCONSISTENT-GO | Verified fixed under original conditions | Contradictory coverage, mismatched scope, and malformed blocked-list inputs are rejected by both validate and report with exit 2; no GO report is produced. |
| WB-EXECUTION-RUNNING-GO | Verified fixed under original conditions | The pass linked to a running execution is rejected by validate/report with exit 2. The companion failed-execution-state input validates, then reports HOLD with an execution-completion reason. |
| WB-PLAN-MISSING-PRESET | Verified fixed under original conditions | Run rejects the original plan with `plan requires a valid preset` before creating its output directory. The original command marker's content hash and nanosecond mtime are unchanged. |

The original valid plan still executes with exit 0, its Markdown session validates, and its locally inspectable evidence produces GO for `fixture-v1`.

Original failures and inputs remain under `../forward-workbench`; retest outputs are new files here. `command-index.json` preserves exact argv, exit codes, output, and observation timestamps. `checks.json` records individual assertion outcomes and input hashes. `qa-session.json` was assembled and validated using the workbench. `session-diff.md` retains stable check IDs and shows the three original FAIL results becoming PASS.

Changed setup: scripts are the current uncommitted local implementation, rather than the initial baseline. `tested-source-hashes.json` records exact SHA-256 hashes, and `tested-scripts/` preserves the tested implementation. `source-stability.json` verifies these three scripts did not change during execution. The repaired report also verifies local evidence existence. The failed-state fixture references evidence absent from its original mutant directory, so that report contains an additional evidence-inspection HOLD reason; its independent execution-completion reason is also present. The valid regression uses newly generated evidence in the new run directory and therefore remains GO.

Retest coverage is limited to the three issues and the valid command/report path. The original session's other 12 checks are explicitly not reached in the new session, rather than silently reused as fresh passes. No browser/mobile/Windows coverage or broader release certification is implied. No repository modifications or external posting occurred; synthetic fixtures and reports remain for future replay.
