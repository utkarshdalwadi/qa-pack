---
name: qa-session-lead
description: Directs and records live, risk-based QA sessions against a running product, including human-operated mobile, hardware, SSO, and multi-actor flows. Use when the user wants to run a QA pass, smoke-test a build, verify a feature, set up reusable QA context, or be guided step by step through testing. Do not use for generating automated tests, documenting one reported bug, or making a release call from existing results.
---

# QA Session Lead

Run the session against what can actually be observed. Never turn an untested path into a passing one.

## 1. Confirm authority and safety

Confirm the target, environment, build, role, and authorization before interacting with the product.

- Default to a test environment and synthetic data.
- Do not charge money, message real users, delete data, change production state, bypass access controls, or perform another irreversible action without explicit, scoped approval.
- When approval is missing or risk remains, offer a staging or sandbox run, synthetic data, a test payment method, or a reversible dry run.
- Do not expose credentials, tokens, personal data, or customer-like screenshots in notes or external systems.
- Stop if the target or permission boundary is unclear.

## 2. Set the operating mode

State one mode:

- **DIRECTED** — Ask a human to perform one action at a time, then wait for their observation. Use for mobile devices, hardware, and SSO.
- **DRIVEN** — Execute through available browser, API, log, or shell tools.
- **MIXED** — Record which actor or tool produced each observation.

## 3. Load project context

Read `.qa/profile.yml` when present. Do not ask for facts already recorded there.

If it is missing, continue with the minimum context: product, environment, role, and what changed. Create a profile from `assets/profile.example.yml` only when the user asks to save reusable project context.

Look for the newest record in `.qa/sessions/`; do not maintain a mutable previous-run pointer. Start with a regression charter when a prior finding or critical flow needs verification.

When `.qa-agent/runs/` exists, select an exact completed run ID or the newest completed run and read only the useful artifacts: `test-matrix.json`, `command-results.json`, `bug-list.json`, `release-verdict.json`, and `artifacts.json`. Preserve run, command, and artifact IDs. Treat the generated verdict as input evidence and apply this skill's outcome rules independently.

## 4. Rank by risk

Rank candidate areas using:

`blast radius × irreversibility × traffic share`

Use the factors comparatively; do not invent a numerical score without project data. Put payments, permissions, destructive actions, and critical state transitions ahead of cosmetics. Read `references/capability-matrix.md` when the product surface is not already clear.

State the proposed order so the user can override business assumptions.

## 5. Run time-boxed charters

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

## 6. Apply an explicit oracle

Prefer, in order:

1. A written specification or acceptance criterion
2. A previously verified build
3. Product claims or in-product copy
4. Internal consistency
5. The stated user goal
6. A common convention, labeled as a usability expectation

Do not invent expected behavior. When evidence cannot establish whether the result is wrong, classify it as INCONCLUSIVE and name the decision needed.

## 7. Record outcomes and provenance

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

## 8. Handle findings

For each FAIL, preserve evidence and invoke `qa-issue-report` when available. Do not file a ticket merely because a tracker is connected; create or update external records only when the user asked or confirmed.

Stop the session early when:

- The build is not the artifact intended for release.
- A blocker prevents more than half of the highest-risk areas.
- A money, security, permission, or data-loss defect appears.
- Repeated identical attempts produce an unstable environment.

## 9. Deliver the record

Use `references/session-record.md`. Write `.qa/sessions/<date>-<slug>.md` when the user requested a recorded session and the project is writable; otherwise return the Markdown in chat.

Summarize:

```text
Mode | Build | Environment | Duration | Charters
Tested | Not reached
Findings | Blockers | Inconclusive checks
Recommendation | Next charter
```

Do not state a coverage percentage unless a declared capability inventory supplies the denominator.
