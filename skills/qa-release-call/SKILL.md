---
name: qa-release-call
description: Produces an evidence-based GO, CONDITIONAL GO, or HOLD recommendation from existing test results, separating verified behavior from defects, blockers, inconclusive checks, and unreached coverage. Use when the user asks whether a tested build is ready to ship, requests go/no-go guidance, or needs rollback criteria. Do not use to execute the QA session itself.
---

# QA Release Call

Recommend; do not claim authority to make the business decision. Make the evidence and unknowns visible.

## 1. Establish the release target

Identify the exact build, environment tested, release destination, rollout shape, and evidence sources. HOLD when the tested build is not the build intended to ship.

When `.qa-agent/runs/` or equivalent automation artifacts exist, name the exact run IDs and read command results, bugs, verdicts, coverage gaps, and artifact references. Treat an automated verdict as evidence, then reapply these release gates independently.

If no test evidence exists, produce a preliminary readiness gap assessment rather than a release recommendation.

## 2. Separate the evidence

Create four groups:

- **Verified working** — Passed checks with evidence
- **Verified broken** — Failed checks with severity
- **Blocked or inconclusive** — Checks that could not establish an outcome
- **Never reached** — Areas not attempted

Classify timed-out checks as blocked or inconclusive. Classify skipped checks as never reached unless a concrete blocker was observed. Neither state is a pass.

Do not calculate a coverage percentage unless a declared capability inventory provides a denominator. Otherwise list tested and unreached areas.

Validate structured session records with the installed `qa-session-lead/scripts/qa.py validate` when available; run its `report` command for a conservative initial gate, then independently review the evidence and context. Legacy records without declared critical inventory need a gap assessment. Structural validation never proves evidence authenticity. Where supported, also run the session lead's `audit-evidence` against the intended build before relying on local files. Missing, changed, or unverifiable artifacts are review gaps, not proof of a product defect. A matching digest does not establish authenticity or release readiness.

Check observation times, artifact provenance, expected behavior, target/build identity, role/environment consistency, contradictory results, and unresolved retries. Do not use an old PASS to conceal a newer FAIL. Missing artifacts or unsupported expectations are unverified. Diff prior session records when available. Fewer findings alongside less coverage is not evidence of improvement.

## 3. Apply deterministic gates

Recommend **HOLD** when any condition is true:

- The shipping build differs from the tested build.
- An open S1 affects the release path.
- A previously shipped S1 fix was not verified.
- A critical flow is unreachable before the release window.
- A known defect has unbounded blast radius.
- Rollback cannot restore compatibility or protect newly written data.

Recommend **CONDITIONAL GO** when no HOLD condition exists but open S2s, thin coverage, blocked checks, inconclusive checks, or unverified noncritical fixes require named controls.

Recommend **GO** when critical flows were verified, known defects are bounded and accepted, rollback is viable, and no material unknown remains.

For every condition, name an owner and a pass/fail threshold. If an owner or acceptance is unknown, label it unassigned and keep the recommendation provisional; do not invent a person or treat a condition as accepted. “Monitor closely” is not a condition.

Apply project or user quality-gate thresholds as declared. Do not loosen thresholds after seeing the results without recording the decision and owner.

For every reported risk or release consideration, include:

- **Evidence** — The concrete result, diff, metric, or missing critical check
- **Impact** — The user or operational consequence
- **Action** — The smallest useful mitigation or validation
- **Exit criterion** — The observable condition that closes it

Do not issue HOLD without a concrete unblock action. A GO must still name the critical surfaces that were actually verified; “no issues found” alone is not a release argument.

## 4. Define rollback before release

State:

- Trigger metric, threshold, and time window
- Specific watch items derived from findings
- Rollback mechanism and whether it was rehearsed
- Data reversibility or migration implications
- Decision owner

When someone wants to ship with an S1, restate the concrete impact and propose the smallest containment option, such as disabling the affected path or narrowing rollout.

## 5. Deliver the recommendation

Use `references/report-template.md`. Lead with the recommendation and strongest reason, then coverage and unknowns.

Write Markdown first. Convert to another format only when requested and a suitable document tool is available.

Post to a tracker or channel only when the user explicitly asks. Link the full report instead of pasting sensitive evidence.

Avoid:

- Counting many minor issues as equivalent to one critical issue
- Treating blocked or unreached checks as clean
- Calling an unverified fix resolved
- Blocking on speculative risk without concrete evidence


State verified scopes separately: unit, API, browser, mobile, and specialist checks. A GO is limited to the declared product inventory and evidence; undiscovered paths and unsupported specialist coverage stay visible. Never claim universal tester replacement from a small successful run.
