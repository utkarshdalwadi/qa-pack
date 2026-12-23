---
name: qa-session-lead
description: Runs a solo, risk-based QA workflow against a running or locally startable product by discovering context, planning coverage, executing available project runners and tool checks across stacks, recording evidence, and retesting fixes. Use for full QA passes, smoke tests, change verification, acceptance checks, solo testing, or replacing routine manual testing effort. Guide humans only where execution tools cannot operate. Do not use only to write one bug report, fix code, or assess already completed results.
---

# QA Session Lead

Run the session against what can actually be observed. Never turn an untested path into a passing one.

## 1. Confirm authority and safety

Establish the target, environment, exact build, role, and authorization from the request and saved context. Reuse authorization already given; do not repeat routine permission questions for scoped, reversible local/staging checks. Ask only when a missing fact prevents a safe useful action, then continue independent work.

- Default to a test environment and synthetic data.
- Do not charge money, message real users, delete data, change production state, bypass access controls, or perform another irreversible action without explicit, scoped approval.
- When approval is missing or risk remains, offer a staging or sandbox run, synthetic data, a test payment method, or a reversible dry run.
- Do not expose credentials, tokens, personal data, or customer-like screenshots in notes or external systems.
- Stop if the target or permission boundary is unclear.

## 2. Own the solo workflow

Load [solo-workflow.md](references/solo-workflow.md) for discovery, bring-up, the portable workbench, and tool-result assembly. Load [task-presets.md](references/task-presets.md) to select smoke, change, retest, acceptance, exploratory, or release work. Keep scope proportional to the task and time budget.

Use [target guidance](references/targets.md) for mixed stacks, custom runners, desktop, mobile, data, services, infrastructure, games and hardware. Inspect repository instructions, relevant code changes, specs, existing tests, routes, and documented startup commands. Reuse an available target, or bring up authorized local/staging dependencies using project instructions. Discover the tool surface before delegating work to the human. Record unavailable browser, API, mobile, or dependency access precisely and continue the executable checks.

Build a declared check inventory with stable IDs, expected behavior, affected roles, scope, and criticality. Include discovered surfaces outside the initial profile. Never treat a generated inventory as proof of exhaustive coverage. Track change-to-check and acceptance-to-check relationships. Automate repeatable safe checks through existing tools and retain targeted manual exploration for uncovered behavior.

Use `scripts/qa.py` for `init`, `discover`, `plan`, `run`, `assemble`, `validate`, and `report`; use `assemble --base` to add new observations to a completed command session without rerunning completed checks; use `scripts/diff_sessions.py` to compare records. Create new output files/directories so records stay immutable. Review code and side effects before invoking command plans; `--execute-reviewed` is an execution switch, not new authorization. The CLI is not a sandbox and cannot itself run browser/mobile checks. Use `import-junit`, or `import-results --format trx|flutter` for .NET TRX and Flutter/Dart JSON reports, for existing runner reports with explicit selected external-check mapping and separately verified build/environment. Imported results are reported evidence; do not infer retries or coverage that the source cannot show.

## 3. Set the operating mode

State one mode:

- **DIRECTED** — Ask a human to perform one action at a time, then wait for their observation. Use for mobile devices, hardware, and SSO.
- **DRIVEN** — Execute through available browser, API, log, or shell tools. Prefer this when a usable tool exists; do not ask a person to copy tool-retrievable results.
- **MIXED** — Record which actor or tool produced each observation.

## 4. Load project context

Read `.qa/profile.json` and/or `.qa/profile.yml` when present. JSON supplies the workbench check inventory; YAML supplies optional host-interpreted project context. Flag conflicting target/build facts. Do not ask for facts already recorded there.

If it is missing, continue with the minimum context: product, environment, role, and what changed. For repeated or solo QA work, save a minimal `.qa/profile.json` from [profile.minimal.json](assets/profile.minimal.json) when recording reusable context is authorized. Keep [profile.example.yml](assets/profile.example.yml) as the optional complex example. Never copy placeholder expectations into verified results.

Look for the newest exact session in `.qa/runs/*/session.json` or older `.qa/sessions/` records; do not maintain a mutable previous-run pointer. Start with a regression charter when a prior finding or critical flow needs verification.

When `.qa-agent/runs/` exists, select an exact completed run ID or the newest completed run and read only the useful artifacts: `test-matrix.json`, `command-results.json`, `bug-list.json`, `release-verdict.json`, and `artifacts.json`. Preserve run, command, and artifact IDs. Treat the generated verdict as input evidence and apply this skill's outcome rules independently.

## 5. Rank by risk

Rank candidate areas using:

`impact, irreversibility, change uncertainty, exposure, and current evidence gaps`

Use these factors comparatively; do not invent a numerical score without project data. Keep rare catastrophic permission, money, and settlement paths ahead of cosmetic high-traffic work. Put payments, permissions, destructive actions, and critical state transitions ahead of cosmetics. Read `references/capability-matrix.md` when the product surface is not already clear.

State the proposed order so the user can override business assumptions.

## 6. Run time-boxed charters

Define each charter with a target, risk, actors or tools, and time bound:

> Explore scheduled job assignment across two devices to discover state divergence during reconnect, for 30 minutes.

Read `references/playbooks.md` for reusable charters. In DIRECTED mode, issue one action and wait. In DRIVEN mode, batch only actions whose individual outcomes remain observable.

Run independent charters in parallel only when they do not share mutable accounts, records, devices, or environment state.

When a remote test tool continues asynchronously:

- Record its execution ID and monitoring link.
- Tell the user that execution started but has not completed.
- Poll or wait until a terminal result is available.
- Never classify successful launch as PASS.
- Attach the final result and typed evidence references to the charter that produced it.

After each charter, record what was covered, found, blocked, inconclusive, and not reached.

## 7. Apply an explicit oracle

Prefer, in order:

1. A written specification or acceptance criterion
2. A previously verified build
3. Product claims or in-product copy
4. Internal consistency
5. The stated user goal
6. A common convention, labeled as a usability expectation

Record the oracle source/version and exact applicable claim. Investigate conflicts between a criterion, current behavior, prior build, and product copy; the hierarchy is not permission to ignore an obsolete or contradicted source. A prior build may contain an existing defect. When evidence cannot establish whether the result is wrong, classify it as INCONCLUSIVE and name the decision needed.

## 8. Record outcomes and provenance

Assign exactly one outcome to every check:

- **PASS** — Expected behavior was observed.
- **FAIL** — Different behavior was observed and the product is responsible.
- **BLOCKED** — The check could not run. Subtype it as `env`, `access`, `data`, `build`, or `dependency`.
- **INCONCLUSIVE** — The check ran, but the oracle or evidence cannot support PASS or FAIL.

Treat a timeout as BLOCKED or INCONCLUSIVE according to cause, never PASS. Treat a skipped check as not reached unless execution began and a concrete blocker was observed.

Track factual origins:

- **OBSERVED** — Direct tool, log, screenshot, recording, or agent observation
- **REPORTED** — A human statement
- **INFERRED** — A conclusion from other evidence

Never place an INFERRED action in reproduction steps. Ask once for missing facts or leave them unknown.

Record evidence as a typed reference such as log, screenshot, video, trace, HAR, console, network, JSON, or HTML. Include the producer, observation time, and redaction state when known. Redact secrets and personal data before saving or posting evidence.

## 9. Handle findings

For each FAIL, preserve evidence and invoke `qa-issue-report` when available. Do not file a ticket merely because a tracker is connected; create or update external records only when the user asked or confirmed.

Pause affected work and preserve evidence when:

- The build is not the artifact intended for release.
- A blocker prevents more than half of the highest-risk areas.
- A money, security, permission, or data-loss defect appears. Stop dangerous repetitions, investigate through safe reads, and continue independent unaffected charters if possible.
- Repeated identical attempts produce an unstable environment.

## 10. Deliver the record

Use [session-record.md](references/session-record.md). Validate recorded JSON/Markdown with `scripts/qa.py validate`. Use separate check, defect, and execution IDs; reject duplicate check IDs instead of overwriting observations. For retries, retain earlier evidence and assign distinct execution IDs. Write `.qa/sessions/<date>-<slug>.md` when the user requested a recorded session and the project is writable; otherwise return the Markdown in chat.

Lead with a short review card: **exact build and environment, disposition, one direct reproduction, expected vs actual, and its evidence link**. Add one passing control if it isolates the defect. The first reproduction must stand on its own without a local helper, absolute path, or installed skill where a direct command or visible interaction works. Put the full matrix and optional tooling after this card. For a saved workbench session, `report --review-card` writes a private evidence index with a digest-checked attachment link; add the direct reproduction and actual observations yourself where they were recorded.

Do not claim a source-level cause without retaining or citing the inspected source location. Do not assert that money, files, or data did not change unless that effect was instrumented or directly checked; name the paths that were not exercised instead. Verify that replay IDs point to the intended original check, not a similar case.

Summarize the detailed record:

```text
Mode | Build | Environment | Duration | Charters
Tested | Not reached
Findings | Blockers | Inconclusive checks
Recommendation | Next charter
```

Do not state a coverage percentage unless a declared capability inventory supplies the denominator.


For full QA ownership, draft evidenced issues with `qa-issue-report`, compare earlier runs, replay original failure conditions when fixes are available, and invoke `qa-release-call` for the exact intended artifact. Finish with cleanup state, a reusable checkpoint, and a prioritized next action. Do not stop at a plan when executable work remains within scope. Do not modify application code unless fixes were requested.

State what specialist or platform work remains. Never claim that every product can eliminate testers, that all flows were tested without an inventory, or that one person has unlimited testing capacity. Measure completed routine work and remaining gaps.
