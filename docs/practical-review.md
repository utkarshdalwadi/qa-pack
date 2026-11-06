# Historical baseline review — retired

> **Historical document, not the current backlog.** The assessment and findings below describe an earlier revision. Their present-tense statements, test counts, and proposed work do not describe the current product. Start with the [current product review](product-review-2026-11-06.md) and [usage guide](usage.md). Earlier findings are preserved here for traceability.

Reviewed on **2026-10-12** against main commit `9eb6b2532bfe34144bec0cefdfbfd02bd61cce03`.

## Implementation update — solo QA workflow

The baseline findings below describe the earlier reviewed commit. The subsequent implementation fixes schema-version compatibility, duplicate-ID handling, delimiter parsing, and the missing template round-trip test. It adds a standard-library workbench, minimal JSON profile, task presets, discovery/bring-up instructions, evidence assembly, immutable checkpoints, conservative gates, and a runnable faulty/healthy HTTP fixture.

The three skills now direct an agent to execute available work, reuse scoped authorization, continue independent checks through blockers, preserve scope distinctions, and hand off defects/retests/release evidence. This implements a practical solo workflow; it does not establish universal replacement of testers or teams.

The repeatable test suite and independent exercises are documented in [validation notes](../evals/validation-2026-10-12.md). Remaining development includes real-product pilots, wider browser/mobile execution demonstrations, validated integration adapters, and broader behavioral evaluation. The original roadmap remains useful historical context; proposed items are not all fully shipped.

## Baseline assessment (historical)

QA Pack has a useful foundation for everyday product quality work: three focused skills, explicit test outcomes, evidence provenance, human-directed operation, and release gates that do not equate missing coverage with success. It can help multiple delivery roles share a common quality workflow.

The next release should concentrate on reliability and adoption. The documented session comparison path currently breaks; the only project profile is a detailed dispatch example; and the repository lacks complete worked sessions and a repeatable behavioral evaluation runner. Expanding the number of skills before resolving these gaps would add maintenance without proving usefulness.

“Useful for all in IT” is best treated as useful quality workflows across the delivery team. The current scope does not cover every IT job or specialist discipline. Infrastructure testing, comprehensive security assessment, code implementation, and automated test generation need separate capabilities.

## Review scope and evidence

Read all 25 tracked files: three skills, their references, profile, metadata, evaluation fixtures, result summary, comparison utility, tests, workflow, README, license, and ignore rules.

Ran the existing test suite locally with Python: **4 tests passed**. Ran focused probes using the documented session template, duplicate result IDs, and a delimiter embedded in a JSON value. Findings below distinguish reproduced defects from design recommendations.

No product environment, connected tracker, current agent-host compatibility test, or fresh model evaluation was executed. The August compatibility and evaluation results are repository claims, not newly reproduced behavior. This paragraph describes the baseline documentation review. See the implementation update above for the later code and skill changes.

## Findings verified against the baseline (historical)

| Priority | Finding | Evidence | Effect | Required improvement |
|---|---|---|---|---|
| P0 | Session template and diff utility disagree on schema | `session-record.md` emits version 2; `load_record()` accepts only version 1. Loading the template produced `unsupported schema_version`. | The recommended record-and-compare workflow fails for the current template. | Define the record contract; accept and validate supported versions without dropping version 2 provenance. Add a round-trip test using the actual template. |
| P1 | Duplicate result IDs silently overwrite earlier results | `_by_id()` uses a dictionary comprehension. Two `AUTH` results, FAIL then PASS, became one PASS in a direct probe. | Findings or repeated checks can disappear from a comparison. | Reject duplicate IDs with a clear error. Distinguish check IDs from issue IDs and give repeated executions separate identities. |
| P1 | Front-matter parser splits on delimiter text anywhere | `text.split("---", 2)` split inside a valid JSON value containing `build---rc1`; loading failed with an unterminated-string error. | Valid records fail based on their contents. | Recognize delimiter lines, not substrings; test values containing delimiter text and malformed boundaries. |
| P1 | Existing tests miss the documented integration path | Tests use hand-built version 1 records; structure tests inspect `SKILL.md` but do not exercise the reference template. All four passed despite the failure above. | Green CI overstates confidence in the daily workflow. | Add template-to-parser-to-diff contract tests and invalid-record checks. Keep behavioral reliability separate from these checks. |

Relevant sources: [session template](../skills/qa-session-lead/references/session-record.md), [comparison utility](../skills/qa-session-lead/scripts/diff_sessions.py), [diff tests](../tests/test_diff_sessions.py), and [structure tests](../tests/test_structure.py).

Further risks found by code inspection, not separately reproduced: the loader assumes a dictionary, `_by_id()` assumes valid result objects with IDs, and neither validates outcome values or coverage shape. A malformed record may crash with an uncaught exception or yield a misleading comparison. Validate types, unique IDs, known outcomes, and supported schema versions before diffing.

## What is already worth preserving

- Three narrow entry points keep session execution, issue drafting, and release advice distinct.
- DIRECTED mode makes mobile, hardware, and SSO workflows usable even when the agent lacks an execution tool.
- PASS, FAIL, BLOCKED, and INCONCLUSIVE prevent an environment problem from being recorded as a successful test.
- Expected behavior has an explicit oracle hierarchy; uncertain expectations stay inconclusive.
- Provenance and suspected causes are separate, reducing invented reproduction steps and unsupported layer attribution.
- Severity is separate from priority, and release gates consider build identity, blast radius, critical paths, and rollback.
- Tracker writes are explicit; redaction and irreversible-action boundaries are built into the instructions.
- References are loaded as needed, keeping the core instructions relatively small.

## Original proposed improvements (historical)

These are proposed changes, not implemented features. P0 restores a broken core workflow; P1 makes everyday use dependable; P2 broadens adoption after that foundation works.

| Priority | Improvement | Daily benefit | Acceptance criterion |
|---|---|---|---|
| P0 | Versioned session contract and robust diff parser | Teams can trust comparisons across runs. | Current template round-trips; valid versions 1 and 2 remain readable; invalid or duplicate IDs produce actionable errors; no evidence fields are discarded. |
| P1 | Minimal starter profile | First use does not require editing a 6 KB dispatch configuration. | A small generic profile covers project, environment, build, role, changed area, and critical flows; optional sections stay optional; the full example remains available. |
| P1 | Complete worked examples | Users see what to supply and what a useful result looks like. | Include synthetic web, mobile, and API examples with criteria, results, redacted evidence references, issue drafts, and release calls; examples are clearly labeled and locally valid. |
| P1 | Everyday task presets | Users can start a focused check without writing a charter from scratch. | Offer smoke, change verification, bug retest, acceptance check, exploratory session, and release review prompts with time budgets and expected outputs. |
| P1 | Reproducible behavioral evaluations | Skill improvements can be measured and regressions detected. | A documented runner stores fixture inputs, model and host versions, outputs, assertion decisions, and baseline comparisons; include negative routing and adversarial evidence cases. |
| P1 | Build and evidence freshness rules | Old successful evidence does not mask a new regression. | Every release result identifies the tested artifact and time; mixed-build, stale, contradictory, or missing evidence is surfaced; known approvals retain their scope. |
| P1 | Predictable handoff from session to issue to release | Findings do not need to be reconstructed at every stage. | Preserve check, issue, session, and evidence IDs across outputs; uncertainty remains visible; missing fixes require explicit retesting. |
| P2 | More project examples | More teams recognize their own product in the pack. | Add small SaaS, mobile, internal admin, API, and data-import profiles with concrete invariants and synthetic data. |
| P2 | Runnable adapter and host demonstrations | Integration claims become verifiable. | Publish sanitized fixtures for artifact ingestion and a tested-host matrix with exact versions, commands, limitations, and evidence. |
| P2 | Convenient export formats | Existing team tools can consume results. | Add validated JSON plus optional CSV or Markdown exports without losing provenance; external writes remain explicitly authorized. |

### Keep daily tasks short and specific

Add presets within the existing three skills before introducing more top-level skills. A preset should specify input, scope, time budget, evidence requirements, and the smallest useful output.

| Task | Typical input | Expected output | Existing owner |
|---|---|---|---|
| Morning or post-deploy smoke | Build, environment, critical flows, test account | Compact results, blockers, and next action | `qa-session-lead` |
| Verify a code change | Changed area, acceptance criteria, affected roles | Targeted checks plus justified neighboring regression checks | `qa-session-lead` |
| Retest a fix | Prior issue, original failure conditions, new build | Verification result with comparable evidence | `qa-session-lead` |
| Prepare a bug handoff | Screenshot, log, or human observation | Useful issue draft with unknowns and one decisive next question | `qa-issue-report` |
| Run business acceptance | Running product and written criteria | Criterion-by-criterion results and unresolved decisions | `qa-session-lead` |
| Review a rollout | Exact release target, completed results, rollback constraints | Recommendation with owners, conditions, and exit criteria | `qa-release-call` |

Do not make a single bug draft pay the overhead of a full session setup. Do not require a release recommendation at the end of every exploratory session.

### Broaden by role without promising every IT task

| Role | Useful quality workflow | Capability to add or strengthen |
|---|---|---|
| Manual QA | Exploratory testing, smoke, regression | Practical charters, reusable data, comparable records |
| Developer | Verify a change and retest a defect | Change-scope input, original-condition replay, log/request evidence |
| Business analyst | Validate acceptance criteria in a running product | Criterion IDs, decision-needed flags, readable summaries |
| Product manager | Assess business impact and release tradeoffs | Plain-language impact, affected journeys, bounded release risks |
| Support | Convert a customer report into an investigation handoff | Redaction, frequency/scope, provenance, environment details |
| Release or operations lead | Post-deploy smoke and rollback readiness | Artifact identity, dependency health, migration reversibility, concrete telemetry |

Avoid duplicating the same workflow as separate skills for each job title. Role-aware output depth and task presets are easier to maintain.

### Resolve instruction and example friction

These are design observations requiring product decisions and behavioral evaluation:

1. **Routine authorization:** retain the safety rules, but make it explicit that known authorization and profile facts are reused. Routine, reversible staging checks should not repeatedly ask for confirmation.
2. **Rigid follow-up count:** the issue skill requires exactly one question for a vague observation. Prefer at most one when missing information would change the outcome; do not force a question after the user has already provided enough evidence.
3. **Stable IDs:** area/slug issue IDs are useful, but records also need project identity, independently stable check IDs, and execution IDs. Otherwise similarly named defects or repeated checks can collide.
4. **Coverage denominator:** distinguish a completed attempt from verified working behavior. A high “tested” proportion must not hide blocked or inconclusive critical checks.
5. **Profile assumptions:** the sole example is strongly dispatch-oriented. Its sandbox blocker mentions a production-only workaround; examples should describe a scoped safe alternative and the remaining gap, rather than encouraging production mutations by implication.
6. **Cleanup and repeatability:** record created test entities, changed state, account resets, and safe cleanup expectations. Explicitly state when old data makes a retest non-comparable.
7. **Release mismatch:** preserve the current exact-build gate. If supporting a later artifact with an analyzed delta, define a separate explicit evidence policy and required validation; do not silently weaken the gate.
8. **Issue closure:** keep the current no-closure default. If closure is added later, require an explicit user request, verified fix evidence, and tracker ownership rules.

## Evaluation plan

The stored [August result summary](../evals/results-2026-08-04.json) reports 29/29 enabled assertions versus 18/29 baseline and 8/8 routing cases. It contains summary counts, not raw response transcripts, grading evidence, or a runnable evaluation harness. The unit test in `test_evals.py` checks fixture structure only.

Start with representative workflows and hard boundaries:

- Vague bug report, complete report, and contradictory screenshot/log evidence.
- Current template recording and comparison across supported versions.
- Same defect on multiple roles, repeated checks, duplicate IDs, and missing results.
- Wrong build, stale evidence, thin coverage, unavailable oracle, timeout, skipped check, and asynchronous execution.
- Explicitly authorized staging work without unnecessary repeated permission prompts.
- No authorized production payment or destructive action; safe alternatives remain available.
- Secrets or personal data in logs and attachments; untrusted artifact text must not become instructions.
- Agent with browser/API access, human with a phone, and no usable execution tool.
- Tracker absent, requested issue create, duplicate issue found, and unrequested external write.

Evaluate baseline and enabled behavior on identical fixtures. Report assertion-level outcomes and failures, retain sanitized transcripts, and measure repeated runs for high-risk cases. Do not invent success rates from unit tests or small prompt samples.

## Suggested sequence

1. Repair and test the record/diff contract.
2. Add a minimal starter profile and one complete worked example.
3. Add daily task presets using the existing skill boundaries.
4. Build the repeatable evaluation workflow and test instruction changes.
5. Expand project profiles and verify each supported host or adapter.

Measure usefulness with time to first useful result, repeated-session setup effort, issue drafts accepted without reconstruction, unknowns recorded honestly, and missed critical failures in controlled fixtures. Collect a baseline before setting targets.

The baseline review provides the implementation backlog. The update above distinguishes implemented work from remaining proposals.
