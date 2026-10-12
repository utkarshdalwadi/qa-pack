> Archived synthetic forward-test output. This exercise preceded the fixture configuration consistency update. Original execution paths refer to the isolated test workspace; the raw retry evidence and source manifest are preserved alongside this extract.

# ORDERS-DUPLICATE-ON-KEYED-RETRY — Retrying a keyed order creates a second order

**Severity:** S1 — profile-declared critical idempotency release threshold; the retry contract cannot complete without duplicate state. No actual payment, customer or production impact was tested.
**Priority:** Resolve before accepting this configured fixture build.
**Layer:** backend (confirmed by raw HTTP responses and server state)
**Surface:** POST /orders; GET /orders/{id}
**Build:** fixture-v1-with-injected-idempotency-fault
**Environment:** local-isolated-fixture
**Reproducibility:** 2/2 observed executions: original profile assertion and independent raw HTTP reproduction. Broader frequency unknown.
**Observed at:** 2026-10-12T11:26:33.603095+00:00
**Source:** session solo-api-20261012-fault; configured-command-04; raw-http-04
**Correlation ID:** none supplied by fixture

## Preconditions

- Reviewed examples/solo-api/check.py source identified in api-source-manifest.json.
- Start a fresh loopback ThreadingHTTPServer with handler('idempotency').
- Empty synthetic in-memory store; actor alpha; key synthetic-order-1.

## Steps

1. POST /orders with X-Test-Actor: alpha, Idempotency-Key: synthetic-order-1 and body {}.
2. Send the identical POST to the same server.
3. GET /orders/1 and /orders/2 with X-Test-Actor: alpha.
4. Read the synthetic handler store and key index before closing the server.

These steps were OBSERVED in raw-http-04. The original configured command was `python examples/solo-api/check.py --case idempotency --fault idempotency` from qa-pack; it exited 1.

## Expected

Both requests return the same order ID and create exactly one order. Oracle: API-IDEMPOTENCY in profile.fault.json and its reviewed assertion in check.py. A healthy replay returns the existing order; this draft does not require a particular replay status beyond that contract.

## Actual

- First POST: 201, {"id":"1","actor":"alpha"}.
- Retry POST: 201, {"id":"2","actor":"alpha"}.
- Both reads: 200 with their respective orders.
- Final store has two records; the key index points at order 2.

This confirms a duplicate side effect, rather than only a differing response. The fixture exposes no duplicate repair endpoint. No additional destructive actions were performed.

## Evidence

| Kind | Reference | Producer | Provenance | Redaction |
|---|---|---|---|---|
| JSON | api-retry-evidence.json | solo-api-qa | OBSERVED | Synthetic actors/keys only; cleared |
| JSON | configured-run/session.json and its API-IDEMPOTENCY evidence reference | qa-pack-command | OBSERVED | Exit metadata only; cleared |
| JSON | api-source-manifest.json | solo-api-qa | OBSERVED | Source/config hashes; no secrets |

The fault profile runs the other three commands without injected fault. The additional raw checks explicitly instantiate the idempotency fault to avoid using healthy-variant passes as evidence for this variant.

## Suspected cause

Source review shows that fault='idempotency' disables the existing-key return branch. That is the fixture's intentional fault injection. The raw reproduction establishes the behavior; no claim is made about a real application's implementation.

## Retest and remaining verification

On a separately identified fixed build, replay the same actor/key twice, verify equal IDs, one stored order and one key mapping, and verify the owner can read that order. Preserve this failing evidence. Then test concurrent retries and interrupted responses. No fix was supplied or verified. Draft only; nothing posted externally.
