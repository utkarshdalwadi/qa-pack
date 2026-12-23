# Bring your existing tests into QA Pack

QA Pack does not replace your runner. Import a UTF-8 JUnit, .NET TRX or Flutter/Dart JSON report into an existing QA Pack plan by mapping exact testcase identities to declared checks. The import is read-only with respect to the application and the input report.

## Run the optional demo

With Python 3.9+ and Node.js 24, run this from the QA Pack repository:

```bash
python examples/junit/demo.py --out .qa/junit-demo
```

It runs a real test reporter against a tiny synthetic checkout in healthy and deliberately faulty configurations. The normal run has two passes, but the release report still says HOLD: one mobile check was skipped and the browser check never ran. The fault run also records a failed price assertion. Read the generated `demo-summary.json` for the result. Use a new output directory to rerun. The importer itself does not require Node.

## Import into your project

Declare the intended build, environment, and checks in a profile. For each check backed by this runner, set its method to `external` and select the check in your plan. Set scope and expected behavior honestly. Match on exact `classname` and `name` (use an empty classname only if the report has none):

```json
[
  {"id": "PRICE-DISCOUNT", "classname": "checkout", "name": "discount is applied", "failure_is_product_assertion": true},
  {"id": "ORDER-EMPTY", "classname": "checkout", "name": "empty orders are rejected"}
]
```

Only enable the failure flag for a test you have checked really represents a product assertion. Without it, a failure cannot establish the product defect. Match the expected build using the pipeline's build or artifact identity and get the source build/environment from the actual run metadata independently. The XML cannot authenticate these values.

```bash
python skills/qa-session-lead/scripts/qa.py import-junit \
  --plan .qa/plan.json --report .qa/runner.xml --mapping .qa/junit-map.json \
  --source-build checkout-rc7 --source-environment staging --out .qa/imported
python skills/qa-session-lead/scripts/qa.py audit-evidence .qa/imported/session.json \
  --target-build checkout-rc7 --require-digests
python skills/qa-session-lead/scripts/qa.py report .qa/imported/session.json \
  --target-build checkout-rc7 --out .qa/review.md
```

Repeat `--report` for up to 16 reports from the **same** build and environment. The importer accepts up to 4 MiB per XML file and 20,000 testcases across the set; identical identities across shards remain inconclusive rather than choosing the latest result.

Successful import means it created a valid record, not that any test passed. The evidence audit can pass if files match even when the release gate is HOLD. All imported outcomes use reported, not directly observed, provenance.

| Runner evidence | QA Pack result |
| --- | --- |
| One plain pass | Pass for the mapped check only |
| Skipped/disabled case | Blocked |
| Error, uncertain failure, conflicting status, duplicate or visible retry | Inconclusive |
| Failure from a mapped product assertion | Fail, with declared severity |
| Mapped case absent | Not reached; no fabricated observation |
| Unmapped testcase | Counted but cannot add coverage |

Attribute-only hints such as `disabled="true"`, `executed="false"`, `retry="1"` or `flakyFailure="true"` yield an inconclusive result. Use an explicit `<skipped/>` element for a confirmed skip. A text criterion must contain more than whitespace.

The importer uses matching one-to-one identities only. It does not infer checks from suite totals, test names, or XML messages. It recognizes Maven Surefire-style visible retry markers and repeated identities, but cannot discover retries that a runner hides. See [Surefire's retry report format](https://maven.apache.org/surefire/maven-surefire-plugin/examples/rerun-failing-tests.html) and [Node's JUnit reporter](https://nodejs.org/api/test.html#test-reporters).

Outputs are a session, its reusable observations, an import manifest, and fingerprinted fixed-field evidence records. The importer does not copy raw test names, XML messages, logs, stack traces, or the raw XML into the handoff. The review plan and original report may still contain secrets; don't publish them or add the `.qa/` directory to git. Retain the original XML privately if you need to inspect the source later. The source digest is a cross-reference, not proof of source identity.

For a mixed run, place a new continuation record in the importer output directory, where its incoming evidence links resolve. Use the same plan with `assemble --base` and the imported `observations.json`. Existing rules only allow replacing blocked placeholders. Keep both sessions and use their common evidence root when reviewing rebased evidence. See the [workbench continuation guide](usage.md).

## Verification for this revision

The local Python suite ran 93 tests. The Node.js 24 fixture generated actual JUnit XML for both scenarios: the healthy run imported two passes and one blocked mobile check; the faulty run imported one pass, one declared product failure and the same blocked mobile check. The browser check was not reached in either. The strict evidence audit matched all three snapshots in both runs, while both declared release gates correctly remained HOLD. A mixed-run regression verified that importing a reported result preserved the original command record without executing that command a second time. Maven, hosted CI, Windows and live browser/device coverage were not exercised in this revision.

## .NET TRX and Flutter reports

`import-results` takes the same plan, mapping and build flags as `import-junit`, plus `--format junit|trx|flutter`. Every format goes through the same classifier, so skips, errors, retries and duplicate identities are treated the same way, and no messages, output or stack traces are copied.

**.NET (TRX):** produce the report with `dotnet test --logger "trx;LogFileName=results.trx"`. Map `classname` to the test's class from its definition (any `, Assembly, Version=...` suffix is dropped) and `name` to the result's `testName`. `Passed` is a pass, `Failed` a failure, `NotExecuted` a skip, and `Error`, `Timeout` or `Aborted` a runner error. Any other outcome, such as `Inconclusive`, stays inconclusive.

```bash
python skills/qa-session-lead/scripts/qa.py import-results --format trx \
  --plan .qa/plan.json --report TestResults/results.trx --mapping .qa/trx-map.json \
  --source-build api-1.4.2 --source-environment staging --out .qa/imported-api
```

**Flutter or Dart:** save the machine-readable output with `flutter test --machine > results.json` (or `dart test --reporter json`). Map `classname` to the test file from `test/` onward, such as `test/cart_test.dart`, and `name` to the full test name, including its group names. Hidden loading entries are ignored, plain progress lines are skipped, and a test that started without finishing stays inconclusive.

```bash
python skills/qa-session-lead/scripts/qa.py import-results --format flutter \
  --plan .qa/plan.json --report results.json --mapping .qa/flutter-map.json \
  --source-build app-1.6.0+8 --source-environment local --out .qa/imported-app
```

These two readers are tested against small hand-written reports in `tests/test_result_formats.py`, not yet against output from a real project.
