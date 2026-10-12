---
name: qa-issue-report
description: Converts a raw defect observation into an honest, reproducible QA issue with severity, a stable ID, evidence provenance, and evidence-based layer attribution. Use when the user reports something broken, asks for a bug report or ticket, wants severity or frontend/backend triage, or asks to file an issue in a connected tracker. Do not use to debug or fix the defect.
---

# QA Issue Report

Write only what the evidence supports. An incomplete report is better than invented reproduction steps.

## 1. Preserve provenance

Classify working notes as:

- **OBSERVED** — Directly visible in a tool result, log, screenshot, or recording
- **REPORTED** — Stated by a human
- **INFERRED** — Concluded from other evidence

Use only OBSERVED and REPORTED actions in reproduction steps. Put any INFERRED cause in a clearly labeled suspected-cause section.

## 2. Ask only outcome-changing questions

For a vague observation, draft with unknowns and ask at most one outcome-changing follow-up, normally about reproducibility. Ask none when the evidence is already sufficient. Retrieve facts through available authorized tools before asking a human to repeat them.

Consider:

1. Reproducibility: every time, intermittent, or once
2. Scope: one account/device or broader
3. Timing: whether it worked before and what changed
4. Surface: route/screen, build, and environment

Record unknown when the user cannot answer.

Capture the observation timestamp and timezone, source run or execution ID, and correlation or request ID when already available. Do not invent them or ask for them when they cannot change reproduction or investigation.

## 3. Attribute from evidence

Read `references/triage.md`. State one layer and confidence:

- **confirmed** — A decisive check, usually the raw API response or server-side record, establishes ownership.
- **probable** — Several independent checks agree but no decisive check ran.
- **undetermined** — Fewer than two useful checks ran.

Do not infer frontend or backend ownership from the visible symptom alone.

## 4. Rate severity

Use impact and reversibility:

- **S1** — Data loss, wrong money movement, security or permission breach, or an unusable primary flow with no workaround
- **S2** — Broken major flow with a workaround, or unusable secondary flow
- **S3** — Degraded but completable behavior
- **S4** — Cosmetic or negligible edge case

Keep severity separate from priority. Recommend priority only when release timing and affected users are known.

## 5. Assign a stable ID

Use `<AREA>-<DEFECT-SLUG>`, such as `PAY-DUPLICATE-ON-RETRY`, within the project identity. Preserve separate check IDs and execution IDs. Link related checks to the stable defect ID; do not collapse repeated observations into one lost result.

Search existing project records or the tracker before creating a new ID. Combine surfaces only when evidence points to the same root defect. Preserve separate IDs when ownership or cause differs.

## 6. Write the issue

```markdown
## <ID> — <defect-focused title>

**Severity:** S<n> — <impact>
**Layer:** <app | backend | portal | environment | data | undetermined> (<confidence>)
**Surface:** <module, screen, or route>
**Build:** <identifier>  **Environment:** <name>
**Reproducibility:** <every time | intermittent n/m | once | unknown>
**Observed at:** <timestamp and timezone, if known>
**Source:** <session, run, execution, or command ID, if known>
**Correlation ID:** <request or trace ID, if known>

### Preconditions

### Steps

### Expected

### Actual

### Evidence

### Suspected cause

### Blocked verification
```

Omit genuinely empty optional sections. Never pad them with assumptions.

For each evidence item, preserve its kind, reference, producer, provenance, and redaction state when known. Accept typed artifact references from `artifacts.json` or an equivalent manifest. Redact secrets, credentials, personal data, and customer-like test data before saving, attaching, or posting evidence.

## 7. Handle batches and trackers

For several findings, order by severity and then layer. Point out a likely shared cause before proposing multiple tickets.

Read `references/connectors.md` before any tracker action. Search for the stable ID first. Create or update an external issue only when the user explicitly asked or confirmed. Show a bulk list before creating multiple issues; use existing explicit scoped bulk approval when present, otherwise obtain it. Do not ask again for approval already granted for that exact list and destination. Never close issues.

Return Markdown when no suitable tracker is available or external writes were not requested.

