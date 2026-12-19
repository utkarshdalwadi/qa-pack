# QA handoff pilot: checkout discount boundary

## Outcome

QA Pack **did not win on first reproduction time** in this pilot. Both independent execution agents found the same seeded shipping/promotion regression, and each reviewer reproduced it and verified a passing control. QA Pack's concrete advantage here was a machine-checkable evidence record. Its handoff was also longer and made two unsupported additional assertions.

| Measure | Plain agent | Agent with QA Pack |
| --- | ---: | ---: |
| Functional CLI executions in producer run | 16 | 16 |
| Supported execution verdicts (passes / failures) | 16 (13 / 3) | 16 (12 / 4) |
| Unsupported additional behavioral or implementation assertions | 0 | 2 |
| Reviewer time to first observed reproduction | 2.27 s | 3.99 s |
| Seeded defect reproduced by reviewer | Yes | Yes |

One QA Pack failure was an explicit replay, so higher failure count is not higher defect count. The supported count covers actual test-outcome claims, not every incidental operational statement. The QA Pack handoff asserted that no money moved (the payment path was not measured) and named an exact source-level cause without retaining a source inspection reference. Its repeat also used a stale check label, though exact arguments identified the case. The plain arm's runner exits were specified by source but its *historical outer runner exit* was not independently retained; that is not counted as a checkout outcome.

### Evidence integrity check

On a fresh copied QA Pack run, strict auditing matched **26/26** attachments before review. Adding a newline to one attachment in another copy produced **25 matched, 1 digest mismatch**, with audit exit 1. The original was not altered. This establishes useful detection of changed recorded bytes on transfer, not the authenticity of observations or a release approval.

### Product decision

Do not market this as faster QA. The short review path is the priority: put build, disposition, one minimal reproduction and paired control, exact expected/actual, and one evidence link at the top. Keep the detailed matrix separate, retain source observations before asserting root cause, and avoid claiming side effects were absent unless they were actually checked. Keep stable links between a replay and the original check. The session lead now asks for this review-first format; it has not been timed in a rerun.

## Method and how to rerun

- Both independent producer sessions used the same default agent model, Python 3.12.16, terminal tools, four-minute maximum, ten terminal-invocation maximum, identical fixture/spec files, and the same requested deliverable. One had the QA Pack skill installed from commit `5f1cdeaf10befc6999f7342ce2224ec52e7f1b5d`; the other used its normal QA approach. Each had a separate fixture copy and was instructed not to inspect the other arm.
- Two fresh reviewer sessions each received only one copied handoff and fixture. They were not told the treatment label or expected bug. Artifact formatting and tool references can reveal the workflow; this is not full blinding. They could not read checkout source for reproduction. They timed the interval from first read of the handoff to the first observed faulty quote, before auditing claims. Elapsed time includes reviewer and shell overhead; it is not time to complete the full review.
- Each reviewer checked the first regression and one passing case through the same CLI, then compared named verdicts with retained evidence. Each actual execution counts once even if described twice. Unsupported root-cause or behavioral assertions are separate from verdicts and explicit limits.
- The checkout SHA-256 in both arms was `7dbe13a498aa841c9edf71f67942e5492dbe21c852b4a33b5981acd6b064f68b`. The retained software fixture and expected/actual outputs are synthetic; no live app, browser, device, or payment path was exercised.
- This is one fixture and one producer/reviewer per arm. No confidence interval, causal timing claim, or customer productivity claim is justified. On the next test, alternate order and use more independent reviewers on a separate real workflow with approved access.

To reproduce the pricing observation without running the agent experiment:

```bash
python examples/handoff-pilot/replay.py
```

The seeded regression applies a 500-unit discount when merchandise is below the threshold but shipping brings the combined total to it. With merchandise 9999 and shipping 1, the expected discount, tax, and total are **0 / 1000 / 11000**; the CLI returns **500 / 950 / 10450**. At the same merchandise subtotal and zero shipping, both expected and actual are **0 / 1000 / 10999**. The replay also checks qualifying orders, half-up rounding, and negative-input rejection. Its success means the expected benchmark results were reproduced, not that the fixture passed acceptance.
