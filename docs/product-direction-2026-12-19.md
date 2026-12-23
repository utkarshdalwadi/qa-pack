# QA Pack product direction: verifiable QA handoffs

## Recommendation

Build QA Pack as the **evidence and handoff layer for teams that already have a coding agent and test tools**. Start with the developer or QA lead reviewing a mixed run before a merge or release. They need to know which build was tested, which checks did and did not run, and whether the evidence is still usable. Browser drivers, assertion frameworks, test management, and richer hosted dashboards already have strong alternatives.

This is a product hypothesis, not a market-share or performance claim. The scan below uses vendor and project documentation, not hands-on comparative tests or customer interviews.

## Market scan

| Alternative | Documented strength | Implication for QA Pack |
| --- | --- | --- |
| [Playwright Test Agents](https://playwright.dev/docs/test-agents) | Planner, generator, and healer for executable browser tests across popular coding agents | Don't build another browser runner. Accept its artifacts and retain skipped or blocked coverage distinctly. |
| [TestSprite](https://docs.testsprite.com/web-portal/getting-started/overview) | UI/API test generation, execution, replay, editing, and hosted reports | Don't lead with prompt count or automated browser coverage. Test whether local, mixed-tool handoffs are valuable when a team already has tools or cannot use a hosted testing service. |
| [Qase and GitHub](https://docs.qase.io/en/articles/7210938-github) | Managed test runs, GitHub issue links, and CI integration via reporters | Keep the starter path account-free, avoid competing as a test management system, and add interoperability only when a pilot needs it. |
| [dorny Test Reporter](https://github.com/dorny/test-reporter) | Brings structured framework results into GitHub checks and summaries | A prettier report isn't a differentiator. Check that evidence for the intended build actually travels and can still be inspected. |
| [Claude Code Templates](https://github.com/davila7/claude-code-templates) | Searchable components, file previews, and installation | Borrow discovery and transparent setup. Keep the catalog as onboarding, not the product itself. |

## What this revision changes

The previous record validator verifies structure; the existing release report can check that a path exists. Neither verifies that the bytes are the same as the producer recorded. The new evidence audit checks an expected build, local references, sharing flags, provenance for pass/fail claims, and recorded SHA-256 when available. New command and diagnostic evidence receives a digest at capture. Reports for sessions with recorded digests hold the declared gate when evidence fails the audit. A reviewer or pipeline can opt into strict digest mode and get a GitHub Actions summary with counts only.

This is not signed provenance: an untrusted actor who can replace both the record and its files can replace both values. The audit does **not** approve a release, prove that the underlying observation is true, redact files, or grant authority to run or deploy anything.

## Evidence from this revision

Locally, 79 repository tests passed. The synthetic orders run passed four declared API checks and matched eight evidence files in strict mode. Editing one saved attachment caused a digest mismatch, made the audit exit 1, and changed the declared-check report from GO to HOLD. The counts-only summary was exercised against a local stand-in for the GitHub summary file. A hosted GitHub Actions run, live product pilot, and comparative adoption results are not yet verified.

A [controlled synthetic handoff pilot](../evals/handoff-pilot-2026-12-19.md) found the same defect in both arms and did not show faster review with QA Pack. Strict evidence auditing caught an edited attachment. A [follow-up CSV/SQLite fixture](../evals/review-card-2026-12-19.md) verified the compact card and its links on a different workflow. It measured the artifact, not human review speed. A real workflow is still needed before making adoption claims.

## Priorities and decision gates

1. **Now: make the handoff inspectable.** Run on clean, missing, changed, wrong-build, and legacy evidence. Keep old records readable; no vendor credential, paid dependency, or repository visibility change.
2. **Next: benchmark adoption on two bounded pilots.** Hold model, time budget, build, data, and tooling fixed. Compare a plain-agent run with a QA Pack run in fresh sessions; counterbalance order, and have a second reviewer who didn't run the test inspect the handoff. Run one API/CLI or data change and one real browser change. Count reproducible findings, unsupported passes, missed known regressions, minutes to first defensible finding, minutes for the reviewer to reconstruct the run, and whether a clean checkout can reproduce it. Do not claim superior coverage from the synthetic examples.
3. **First interoperability slice: JUnit.** The [import and runnable handoff demo](junit-import.md) implement explicit build and check mapping, skip/retry handling, and fingerprinted metadata. Validate demand with the pilots before adding further formats. Compare Playwright JSON and .NET TRX using actual adoption friction, not integration count.
4. **Distribution foundation: safe local install.** The [installer](install.md) previews paths, refuses to overwrite modified skills, and copies a manifest of complete packages into Codex, Claude Code, or OpenCode project layouts. Local installation and copied workbench entry points were exercised on Linux. Measure install time and validate host discovery, Windows and a real upgrade before introducing package feeds. Public release notes, Pages, and release automation require separate visibility and scope approval.

For a first LuocoL pilot, use an authorized staging build and existing synthetic admin records. Filter a list, open a record, and return; check list filter and position. Record build, role, route, viewport, and before/after evidence without changing portal data. This is a planned pilot, not a completed run.
