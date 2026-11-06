# Product decisions — 6 November 2026

## Judgment

QA Pack should help one person complete a bounded quality task with inspectable evidence and a usable handoff. Its strongest value is execution/accounting discipline: failed, blocked, inconclusive and unattempted work stay distinct. Synthetic checks do not establish that a company can remove a QA team.

Four independent panels reviewed product value, runtime reliability, QA methodology and adoption from the current source. They ran local experiments rather than relying on the October conclusions. The owner chose improvements to the daily execution loop and deferred speculative platform expansion.

## Keep, improve, simplify, defer

| Decision | What | Why and result |
|---|---|---|
| Keep | Three focused skills | Session execution, one defect draft and release review are separate jobs. Keep session lead as the default entry. |
| Keep | Portable runner, bounded work, immutable results | Useful alongside existing tools without introducing a new automation framework. Preserve failures and source records. |
| Improve | Failure diagnostics | Opt-in snapshots of configured, fresh, caller-sanitized JSON/text reports. Keep stdout/stderr uncaptured. Missing/stale/rejected reports stay visible; attachments do not increase test scope. |
| Improve | Mixed-session continuation | `assemble --base` retains completed command checks, replaces blocked placeholders with new observations, rebases evidence and preserves history. Completed checks require separate retest records. |
| Improve | Source identity and lifecycle | Reject explicit observation/session build/environment contradictions and dangling execution references. Unsourced passes cannot support GO. SIGTERM cleans up active POSIX command groups. |
| Improve | Critical work first | Run selected critical checks first, preserving order within groups. CLI presets are tag filters; the agent performs change analysis. |
| Improve | Retest comparison | Surface changed oracle, role, scope, criticality and evidence producer, even when outcomes are unchanged. Preserve original conditions while testing the replacement artifact. |
| Simplify | Onboarding | Short skill-first README, optional workbench guide, default JSON format, copyable observations and command feedback. Reject untouched starter identities before planning. |
| Simplify | Release wording | Machine output is a declared-check gate with release review pending. The release skill assesses broader evidence, conditions and recovery. |
| Simplify | Historical documentation | Mark old reviews and evaluations historical instead of mixing fixed defects into a live backlog. |
| Remove | Unsupported example settings | Remove notification/export settings and production-only workarounds from optional YAML context. Do not implement exporters just to justify unused settings. |
| Defer | Dashboards, exporters, tracker adapters, role-specific skills | No demonstrated benefit to the core daily task yet; they add maintenance and duplicate host capabilities. |
| Defer | A bundled browser/mobile platform | Use host tools. Demonstrate representative workflows before maintaining another driver stack or claiming cross-platform coverage. |

YAML remains optional agent-readable context for complex coordination, not a second CLI language. External automation artifacts remain optional evidence inputs, with no bundled-adapter claim.

## Findings behind the work

Fresh review reproduced wrong-build evidence accepted under a newer plan, dangling execution references receiving GO, unsourced PASS receiving GO, and active commands surviving SIGTERM. The old 34-test suite passed despite those gaps. New regressions cover them, diagnostics, critical-first execution and continuation.

The HTTP fixture previously asserted response-ID equality while claiming one stored order. It now also checks in-memory order/key cardinality and retains synthetic actual/expected values. That proves no downstream billing, durable persistence, restart or concurrency behavior.

A separate CSV-to-SQLite fixture tests transfer: atomic imports, case-insensitive deduplication, Unicode CSV round-trip and dry-run state. An independent agent used actual CLI calls and database snapshots across RC7, RC8 and a healthy control. It verified an atomicity fix while retaining the deduplication finding. The fixture is an evaluation target with intentionally faulty snapshots, not a production importer.

See [current validation](../evals/validation-2026-11-06.md) for exact checks and limitations. The [October validation](../evals/validation-2026-10-12.md) remains historical.

## Next evidence worth collecting

Pilot the pack against an existing application with a real browser/API journey, changed feature, failing condition, blocked dependency and later fix. Measure time to useful results, human interventions, supported and unsupported defects, critical misses and effort to resume. Compare identical tasks without and with the pack, retaining healthy controls. Do not infer staffing reductions from synthetic pass counts.

Before adding integrations, verify that a developer unfamiliar with a session can reproduce its defect and continue work from the saved record. Specialist security, accessibility, device coverage and performance remain explicit scope decisions requiring suitable tools and evidence.
