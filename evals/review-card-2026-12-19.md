# Review card validation: CSV import rollback

This is a local product check against a second **synthetic** workflow, following the [checkout pilot](handoff-pilot-2026-12-19.md). It is not an independent reviewer timing rerun or evidence that people work faster with QA Pack.

| Build | Invalid second row: export contains only preexisting customer | Valid import on separate database | Declared-check gate |
| --- | --- | --- | --- |
| RC7 | FAIL: exit 2, but the first new row remained | PASS | HOLD |
| RC8 | PASS: exit 2 and no added rows persisted | PASS | GO for these two checks |
| healthy | PASS: exit 2 and no added rows persisted | PASS | GO for these two checks |

The passing RC8 result says nothing about deduplication or other cases excluded from this run. The probe exercises the fixture's import and export CLIs, not source-level inference. It uses fresh temporary databases and synthetic data. Reproduce the original finding, a same-build passing control, and the scoped retest from the repo root:

```bash
python examples/customer-import/review_probe.py --build RC7 --case atomicity
python examples/customer-import/review_probe.py --build RC7 --case valid-control
python examples/customer-import/review_probe.py --build RC8 --case atomicity
```

The first probe exits 1 on the expected mismatch; the other two exit 0. The JSON output gives exact expected and actual exit codes and exported rows. Probe exit 2 is an execution error, not a product failure.

## What the review card changed

- From the same RC7 saved session, the detailed report was 35 lines, vs. 16 for the review card with the passing comparison. The detailed report remains available and unchanged. This is an output-size comparison on one fixture, not a review-time metric.
- Both local relative links resolved to the intended recorded JSON: the failure and the same-build passing control. The card pulled the diagnostic with expected and actual state, not just the command's exit metadata.
- In an isolated copy, adding one newline to the failure diagnostic changed the card's evidence audit to NEEDS REVIEW. It withheld the failure link rather than falling back to otherwise matching exit metadata. Incorrect build and nonterminal sessions are also covered by CLI regression tests.

Next benchmark: use a real, authorized build and have fresh reviewers compare a plain handoff and the QA Pack handoff. Measure time to independently verify the finding and control, unsupported statements, and any unresolved scope gaps. Keep elapsed-time claims out of the README until then.
