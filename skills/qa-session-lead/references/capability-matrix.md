# Capability matrix

Use only the areas relevant to the product. Rank concrete product flows, not this list itself.

When the surface is unfamiliar, generate charters across seven lenses:

- **Structure** — components, dependencies, and boundaries
- **Function** — intended actions and failure behavior
- **Data** — shapes, lifecycle, volume, and invalid states
- **Interfaces** — APIs, UI, integrations, and handoffs
- **Platform** — devices, operating systems, browsers, and networks
- **Operations** — deployment, monitoring, recovery, and support
- **Time** — ordering, expiry, retries, concurrency, and long-running state

Use the lenses to find omissions, not as a requirement to test every cell.

| Capability | High-value checks |
|---|---|
| Authentication | Expiry, logout invalidation, recovery, concurrent sessions, deep links |
| Authorization | Role boundaries, direct API access, tenant isolation, stale permissions |
| Data lifecycle | Create, edit, delete, restore, duplicate, pagination, dirty test state |
| State transitions | Invalid order, retry, double-submit, cancellation, concurrent actors |
| Offline and reconnect | Queued work, conflicts, partial sync, app restart, stale views |
| Multi-actor coordination | Ordering, simultaneity, absence, abandonment, ownership handoff |
| Integrations | Timeout, duplicate callback, partial failure, sandbox drift |
| Notifications | Correct recipient, duplicate send, missing send, sensitive content |
| Payments or entitlements | Idempotency, rounding, retry, reversal, permission boundaries |
| Search and filtering | Empty, large result set, stale index, combined filters |
| Import and export | Encoding, partial failure, duplicate input, secret or PII leakage |
| Audit and observability | Actor identity, timestamps, correlation, redaction |
| Accessibility | Keyboard path, labels, focus, contrast, text scaling |
| Performance | Critical-flow latency, large histories, repeated navigation |

Treat accessibility and performance as triage-level passes unless specialist tooling and explicit scope are available.
