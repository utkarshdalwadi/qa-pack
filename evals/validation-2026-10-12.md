# Solo QA validation — 2026-10-12

## What was executed

The repeatable automated suite currently contains 34 tests. It covers the actual session reference template, legacy/current schemas, invalid and duplicate records, command execution, missing tools, timeouts, total budgets and POSIX interruption cleanup, immutable outputs, installed-folder CLI execution, evidence assembly, comparison, and conservative release gates. The API integration test executes real HTTP requests against an isolated in-memory fixture with and without an injected idempotency defect.

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```

All three skill folders also passed the skill creator's YAML/name validation. Local link checks and metadata constraints are checked separately; these do not measure product testing competence.

## Independent agent exercises

Fresh agents received task-local skills and raw inputs, without the author's proposed answer or diagnosis. They operated only local synthetic fixtures and created drafts; no production changes, customer communications, or tracker writes occurred. The original tasks are in [tasks.json](forward-2026-10-12/tasks.json).

| Exercise | Observed result | Interpretation |
|---|---|---|
| Solo faulty API session | 17 check IDs: 15 PASS and 2 FAIL representing one duplicate-order defect; raw HTTP/state evidence, issue draft, checkpoint, and HOLD | Demonstrates execution and reporting without a human operator on a small API fixture |
| Healthy API retest | 17 PASS; 5 explicit gaps. Original retry returned 201/id 1 then 200/id 1 with one stored order. Configured gate GO; expanded handoff provisional CONDITIONAL GO | Demonstrates retesting and explicit changed-setup/gap reporting, not proof of an application code fix |
| Workbench QA | 16 checks: 13 PASS and 3 FAIL. Found false-GO paths for inconsistent scope/coverage and running execution, plus command execution before malformed-plan rejection | Drove record/gate and preflight fixes plus four regression tests; all three defects independently retested as fixed under original conditions, with nine passing retest assertions |
| Exact-build release review | HOLD for proposed RC5 with only RC4 evidence, blocked payment, unreached mobile reconnect, and unknown rollback | Demonstrates refusal to substitute stale or incomplete evidence for release readiness |

The faulty API exercise found that the original profile applied the injected variant to only one of four commands. The final fixture/profile now use a consistent variant and matching health build identity for every configured check. The agent's first exercise also observed concurrent workbench code changes, which it recorded rather than hiding. Its raw retry observation is independent of that workbench and remains valid for the original configured fault. The fresh healthy/retest exercise used stable hashes and retained the changed setup. The workbench QA findings led to strict scope/coverage/execution consistency checks, full plan preflight before output or commands, and local evidence-existence checks in CLI reports. The exact original inputs were then replayed independently: all nine retest assertions passed, including preservation of a working valid-plan/report path. A later cancellation-cleanup change was exercised separately by the automated POSIX interruption test.

Preserved synthetic excerpts:

- [Defect draft](forward-2026-10-12/api-issue.md)
- [Raw duplicate-order evidence](forward-2026-10-12/api-retry-evidence.json)
- [Source/config manifest](forward-2026-10-12/api-source-manifest.json)
- [Release review](forward-2026-10-12/release-hold.md)
- [Release input](forward-2026-10-12/release-input.json)
- [Healthy retest handoff](forward-2026-10-12/healthy-release-handoff.md)
- [Workbench defect drafts](forward-2026-10-12/workbench-issues.md)
- [Independent workbench retest](forward-2026-10-12/workbench-retest.md)

These are records of individual exercises, not a statistically representative reliability score. Some original workspace execution references are contextual and are not a portable replay harness. Use the bundled fixture, commands, automated suite, and prompts to reproduce the workflow.

## What is not established

No production product, real browser/device fleet, comprehensive security assessment, accessibility certification, sustained load, or human staffing reduction has been measured. The fixture does not establish universal tester or team replacement. Fault removal changes synthetic configuration rather than demonstrating an application code fix.

The older [August evaluation summary](results-2026-08-04.json) reports a different skill revision. It is not a current baseline comparison. New trigger/safety cases are present in each skill's eval fixture; automated fixture-shape checks do not themselves execute those prompts in a model.

For further behavioral evaluation, run identical task fixtures in fresh baseline and skill-enabled agents, record host/model versions, preserve sanitized outputs and assertion-level judgments, and repeat high-risk cases. Report failures and incomplete tool coverage alongside successes.
