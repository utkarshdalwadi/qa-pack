# Optional Python workbench

The skills can use your host's tools without this CLI. Use the workbench when you want a declared inventory, repeatable command execution, structured observations, and comparable session records. Run the examples from the repository root. After copying skills into another project, adjust the script path and use that project's root.

Requires Python **3.9+**, with no third-party Python packages. JSON is the workbench format. The [YAML example](../skills/qa-session-lead/assets/profile.example.yml) is optional context for an agent to read; the CLI does not parse it.

## Run the synthetic HTTP demo

The [orders fixture](../examples/solo-api/check.py) starts an isolated loopback HTTP service and discards its in-memory data. Four checks cover health/build identity, unauthenticated writes, cross-actor isolation, and order idempotency. No external account or installation is needed.

First run the deliberately faulty configuration:

```bash
python skills/qa-session-lead/scripts/qa.py plan --profile examples/solo-api/profile.fault.json --preset release --out .qa/demo-fault-plan.json
python skills/qa-session-lead/scripts/qa.py run --plan .qa/demo-fault-plan.json --out .qa/demo-fault --execute-reviewed
```

The second command deliberately exits **1** because an injected product assertion fails. Continue with:

```bash
python skills/qa-session-lead/scripts/qa.py report .qa/demo-fault/session.json --target-build fixture-v1-with-injected-idempotency-fault --out .qa/demo-fault-report.md
```

Then run the healthy configuration:

```bash
python skills/qa-session-lead/scripts/qa.py plan --profile examples/solo-api/profile.json --preset release --out .qa/demo-plan.json
python skills/qa-session-lead/scripts/qa.py run --plan .qa/demo-plan.json --out .qa/demo --execute-reviewed
python skills/qa-session-lead/scripts/qa.py report .qa/demo/session.json --target-build fixture-v1 --out .qa/demo-report.md
python skills/qa-session-lead/scripts/diff_sessions.py .qa/demo-fault/session.json .qa/demo/session.json
```

Expected: faulty configuration **HOLD**, with a synthetic assertion report recording response-ID equality and stored order/key cardinality; healthy configuration's four declared API checks pass and its scoped gate produces **GO**. These configurations differ: this does not demonstrate an agent fixing code or establish production/browser/mobile readiness. Inspect the session and referenced evidence before using the report.

Outputs are intentionally not overwritten. Choose new plan, run, and report names when repeating the demo. The runner returns **0** for all declared checks passing, **1** if a check fails, and **2** for blocked/inconclusive checks or unreached inventory. A nonzero run exit does not mean the session was lost; inspect the written record. A successful `report` exit means the report was written, not that its gate is GO.

## Create your project's inventory

Add `.qa/` and `.qa-agent/` to your project's `.gitignore`, then create a starter and discovery inventory:

```bash
python skills/qa-session-lead/scripts/qa.py init --out .qa/profile.json
python skills/qa-session-lead/scripts/qa.py discover --root . --out .qa/discovery.json
```

Edit the starter before planning: replace project/build/environment (the observation example below uses build `storefront-rc7`, environment `local`), write real expected behavior, and replace sample flows with checks appropriate to your product. Discovery lists candidate files and executables; it does not read requirements, infer complete coverage, or run discovered code. Ask the agent to inspect those candidates.

A profile check declares `id`, `title`, `scope`, `critical`, `method`, `oracle`, and task `tags`. Use stable check IDs; a check is distinct from a defect and from an execution attempt. `root` resolves from the working directory where you invoke `plan`; check `cwd` resolves within that root. Keep secrets out of the profile and argv.

For a command check, see the [runnable JSON profile](../examples/solo-api/profile.json). Commands use an argv list, with no implicit shell expansion. Define a product-failure exit code only when the reviewed test program distinguishes product assertions from execution errors. Keep unit/build/lint/static checks separate from product checks.

Plan a bounded task:

```bash
python skills/qa-session-lead/scripts/qa.py plan --profile .qa/profile.json --preset smoke --budget-seconds 600 --out .qa/smoke-plan.json
```

Inspect the plan's commands, targets, expected behavior, selected checks, and side effects before execution. CLI presets select tagged inventory; they do not analyze a diff, discover tests, or reproduce defects automatically. Presets are `smoke`, `change`, `retest`, `acceptance`, `exploratory`, and `release`; `release` selects the entire inventory. Unselected checks remain visible as not reached.

The starter contains browser checks. `run` cannot operate a browser: use host tools and assemble observations as below. For reviewed command checks:

```bash
python skills/qa-session-lead/scripts/qa.py run --plan .qa/smoke-plan.json --out .qa/sessions/smoke-01 --execute-reviewed
```

`--execute-reviewed` is an execution switch, not a sandbox or additional authorization. Selected critical checks execute first, preserving relative order within critical and noncritical groups. Commands execute serially with a total time budget. POSIX timeouts kill the process group; Windows timeouts kill only the direct process, so account for child cleanup.

## Record browser or human observations

Use the host's browser/API tools for non-command checks; ask a person only where tools cannot operate. Save actual outcomes in a JSON **list**, not a complete session object. For the starter's `AUTH-LOGIN` check, this is the input shape:

```json
[
  {
    "id": "AUTH-LOGIN",
    "outcome": "pass",
    "provenance": "observed",
    "build": "storefront-rc7",
    "environment": "local",
    "reason": "Authorized test user reached home; protected route rejected access after logout.",
    "observed_at": "2026-11-06T10:00:00Z",
    "evidence": [
      {
        "kind": "log",
        "ref": "evidence/auth-login.md",
        "producer": "host-browser",
        "redacted": true
      }
    ]
  }
]
```

This is illustrative. Replace it with what actually happened and an actual sanitized evidence file; do not copy it as a verified result. The observation build and environment must exactly match the plan. Use `reported` for human observations. Inferred conclusions cannot verify checks. PASS/FAIL require evidence; BLOCKED requires a reason and subtype (`env`, `access`, `data`, `build`, or `dependency`). Unknown expectations or insufficient observations are INCONCLUSIVE. IDs must already exist in the plan; omitted checks stay not reached.

Save the list as `.qa/browser-results.json`, and place its evidence at `.qa/sessions/browser-01/evidence/auth-login.md`. Evidence paths resolve relative to the **output session**, not the observations file. Then:

```bash
python skills/qa-session-lead/scripts/qa.py assemble --plan .qa/smoke-plan.json --results .qa/browser-results.json --out .qa/sessions/browser-01/session.json
python skills/qa-session-lead/scripts/qa.py validate .qa/sessions/browser-01/session.json
```

### Continue a mixed session

For your profile containing reviewed commands and browser checks, the natural path is command run → browser observations → completed record → report. First run the commands; the runner records browser checks it cannot operate as blocked. Perform those checks using the host tools, save the actual observation list above and its evidence, then continue into a **new** session:

```bash
python skills/qa-session-lead/scripts/qa.py run --plan .qa/smoke-plan.json --out .qa/sessions/mixed-01 --execute-reviewed
python skills/qa-session-lead/scripts/qa.py assemble --plan .qa/smoke-plan.json --base .qa/sessions/mixed-01/session.json --results .qa/browser-results.json --out .qa/sessions/browser-01/session-complete.json
python skills/qa-session-lead/scripts/qa.py report .qa/sessions/browser-01/session-complete.json --target-build storefront-rc7 --out .qa/sessions/browser-01/release-complete.md
```

The base must belong to the same plan and tested artifact. Existing command results and their evidence are retained; local evidence references are rebased to their original locations when output moves. New observation references resolve relative to the new output session. Only blocked placeholders may be replaced with actual results; existing PASS, FAIL, or INCONCLUSIVE results require a separate retest record. Preserve the original record and its evidence. A running checkpoint remains an incomplete source and cannot support GO.

## Compare and review

```bash
python skills/qa-session-lead/scripts/qa.py validate .qa/sessions/browser-01/session.json
python skills/qa-session-lead/scripts/qa.py report .qa/sessions/browser-01/session.json --target-build YOUR-EXACT-BUILD --out .qa/sessions/browser-01/release.md
python skills/qa-session-lead/scripts/diff_sessions.py OLD_SESSION NEW_SESSION
```

A report needs the exact shipping build. No executed results or declared critical product checks yields a gap assessment. Missing/failed critical checks, unavailable evidence, or an artifact mismatch prevent GO. Noncritical gaps and rollback controls can require conditions. The agent's `qa-release-call` adds business context, freshness review, named owners, and concrete unblock actions; a CLI recommendation is not approval to ship.

Use a new record for each session/retest and retain earlier results. Missing findings in a later record do not establish fixes. Structural validation checks record consistency, not artifact authenticity or whether an expectation is correct. Session schema versions 1 and 2 remain readable; legacy records may lack what a release call needs.

The runner stores exit metadata and does not capture stdout/stderr. Attach sanitized assertion details, logs, traces, screenshots, or responses when metadata cannot explain the observation. A running checkpoint preserves partial work and cannot support GO. Record created test data and cleanup state for the next session.

## Historical compatibility and evaluations

Manual folder copying is the primary installation path. An alternative recorded with `skills` **1.5.18** on **2026-08-04** was:

```bash
npx skills add . --skill '*' --agent codex claude-code -y --copy
```

That historical check also recorded Codex CLI **0.146.0** and Claude Code **2.1.221**. These are recorded versions, not current compatibility guarantees. Other hosts remain unverified.

The [August evaluation summary](../evals/results-2026-08-04.json) predates the current workflow. [October validation notes](../evals/validation-2026-10-12.md) distinguish automated checks from agent exercises. The [retired baseline review](practical-review.md) preserves earlier findings; use the [current product review](product-review-2026-11-06.md) for present priorities.

## Attach a diagnostic report

Stdout/stderr remain uncaptured. A reviewed command may optionally write an explicitly selected, already sanitized JSON or UTF-8 log file. For example, add this to its check:

```json
"diagnostic_artifacts": [
  {"path": ".qa/reports/assertions.json", "kind": "json", "sanitized": true}
]
```

Paths are relative to the project root. The file must be a fresh regular file written by that command; stale, missing, linked, invalid, or oversized files are recorded as unavailable diagnostics. Snapshots are bounded to 128 KiB total per check and preserve the original declared outcome and scope. `sanitized: true` is the caller's attestation; the collector does not redact or prove the content safe. Review the test's report contents before enabling this option. The HTTP fixture's reports contain only synthetic assertion data and demonstrate this path.
