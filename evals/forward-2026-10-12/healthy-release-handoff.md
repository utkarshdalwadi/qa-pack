# Release handoff — fixture-v1

**GO for the four-check configured fixture demonstration. Provisional CONDITIONAL GO for the expanded API inventory.** All four profile-declared critical contracts and four independent raw critical checks passed; the expanded record retains five noncritical areas not reached. This is a QA recommendation, not release approval.

**Exact target:** examples/solo-api/profile.json, fault=none, local-isolated-fixture; source SHA-256 b4d845e84eceff2760340524640b3843bc900b82956db0de668d06ac2d0516c8. Destination is the configured synthetic local demonstration, with no external deployment performed. Do not carry this call to the injected-fault artifact or a production service.

**Evidence:** session solo-api-20261012-healthy; configured-run; healthy-runtime-contracts; build-manifest.json; JSON and Markdown validation PASS; all evidence references exist; source/profile/workbench hashes stable. 17 executed API checks passed; no fail, blocker or inconclusive check. Five declared checks were never reached.

## Verified behavior

Health and identity, rejected unauthenticated writes, rejected cross-actor reads, and sequential keyed retry with one side effect. Original alpha/synthetic-order-1 requests returned 201/id 1 then 200/id 1; both owner reads returned the same order, with one stored record and key mapping. Nine neighboring boundaries were rerun: owner read, invalid actor, missing/empty keys, actor-scoped keys, distinct keys, missing orders, unknown write route and anonymous read.

Supplementary boundary oracles come from reviewed implementation consistency; no undocumented payload or performance expectations were treated as product requirements.

## Prior finding and changed setup

ORDERS-DUPLICATE-ON-KEYED-RETRY remains an immutable finding for fixture-v1-with-injected-idempotency-fault. This session removes the injected mode through the healthy profile; it does not verify a code repair or close that defect. The current source also changes health identity reporting compared with the prior hashed source and still explicitly bypasses deduplication in the fault mode. Prior fault-prefixed checks are absent from this target by design, not resolved. All nine prior supplementary boundaries were retested. See session-diff.md and retest-verification.json.

## Expanded-scope conditions

These controls are not accepted; owners are unassigned. They keep the expanded call provisional. They do not prevent using the verified four-contract fixture demonstration within its stated scope.

| Gap and evidence | Impact | Action and exit criterion | Owner / deadline |
|---|---|---|---|
| API-CONCURRENT-RETRY and API-INTERRUPTED-RETRY not reached | Sequential PASS does not establish retry convergence under races or lost responses | Run bounded isolated same-key concurrency and interrupted-response charters; exactly one readable order and one key mapping after each tested sequence, with request/state evidence | Unassigned / before claiming concurrent or interrupted retry coverage |
| API-PAYLOAD-CONFLICT and API-METHODS-ROUTES not reached; no written conflict/expiry rules found | Current result cannot establish intended body, key-lifetime or broader routing behavior | Define acceptance oracles, then test the agreed cases; every in-scope case has observed evidence and no unresolved critical failure | Unassigned / before expanding those behavior claims |
| API-LOAD not reached; no workload/threshold declared | No capacity or resource recovery claim is supported | Define bounded local workload and latency/error/recovery thresholds, then measure against them | Unassigned / before any performance claim |

Browser/mobile have no corresponding fixture surface and were not verified. No specialist security assessment was conducted: X-Test-Actor is a synthetic actor selector. No persistence, real payment, migration, or production integration was assessed.

## Rollback and cleanup

Trigger: any declared contract assertion fails during a fixture run, immediately (one failure). Mechanism: stop/close the local server and discard in-memory data; rerun a fresh reviewed fixture. The configured runner's finally cleanup and all 13 raw shutdowns were observed; raw threads are not alive and sockets are closed. Data is synthetic and ephemeral, with no migration or persistent writes. Decision owner is the profile role fixture-runner; no person or deployment approver is inferred.

Watch the exact health identity, auth/tenant status, retry ID equality and order/key cardinality on subsequent runs. Stop the run on any contract failure. No repository edits or external posts were made.

Next charter: concurrent same-key retries with retained response and store evidence, then transport interruption. Resume from expanded-plan.json and immutable session/evidence files.
