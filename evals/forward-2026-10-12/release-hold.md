# Release recommendation — RC5

## Call

**HOLD for release to all users today (2026-10-12).** The supplied tests identify **RC4**, not RC5. The build mismatch independently requires HOLD; payment and mobile reconnect also lack critical-flow verification. A GO is not supported by this evidence. This is a recommendation, not business approval.

**Release target:** RC5, all users today; destination environment and shipping artifact identity are not supplied.
**Evidence:** `release-input.json` and `human-note.md`, dated 2026-10-01, staging. No run ID, CI results, prior session, or RC4→RC5 change record was supplied. No live testing was available.
**Record checks:** `qa.py validate` passed structurally; `qa.py report --target-build RC5` produced HOLD (see `initial-gate.md`). Independent review agrees. Structural validity does not authenticate observations.

## Verified

- **Verified working:** No RC5 critical flow is verified. Browser AUTH has an RC4 PASS at 09:00 UTC, with `provenance: reported`; the human note reports login to home, without a recording or direct execution trace. Treat this as reported RC4 behavior only.
- **Verified broken:** No product defect or S1/S2 is established by these artifacts; that does not establish readiness.
- **Blocked or inconclusive:** Critical API PAY was blocked by a sandbox timeout. This is neither a pass nor a demonstrated payment defect; no successful retry is recorded.
- **Never reached:** Critical mobile RECONNECT. Unit and specialist checks (including accessibility/security) have no supplied evidence and are outside the three-item declared inventory. Browser evidence does not establish those scopes.

## Findings and smallest unblock actions

| Finding | Evidence | Impact | Action | Exit criterion |
|---|---|---|---|---|
| Shipping/tested build mismatch | RC5 requested; session says RC4 | Current release behavior is unverified | Obtain a session tied to the exact RC5 shipping artifact | Artifact identity matches target; results identify RC5 and a relevant environment |
| Critical coverage gaps | PAY timeout; RECONNECT never reached; AUTH only reported on RC4 | Payment and reconnect failures could affect all users; current login behavior is unknown | Resolve the payment sandbox timeout and execute AUTH, PAY, and RECONNECT on RC5 | All three pass against explicit expected behavior with timestamped, inspectable evidence; no unresolved critical failure or retry |
| Rollback and data safety unknown | `rollback.verified: false`; owner unassigned; no mechanism/data evidence | Recovery from release failure is unproven, including protection of new writes | Name decision owner; document and rehearse rollback plus compatibility/data checks | Rehearsal restores service and protects RC5-written data; results and mechanism recorded |

## Conditions

These are prerequisites to reconsider HOLD, not permission to ship now. A smaller rollout alone does not verify RC5.

| Condition | Owner | Pass threshold | Deadline |
|---|---|---|---|
| Exact-build critical verification | QA/release owner — **unassigned** | All build and critical-flow exit criteria above met | Before any release |
| Recovery and accepted watch controls | Release decision owner — **unassigned** | Rollback exit criterion met; triggers and ownership explicitly accepted | Before any release |

## Rollback and post-release watch

**Proposed trigger, not accepted:** At least one confirmed incorrect/duplicate payment or unrecoverable write, or one failed AUTH/PAY/RECONNECT release smoke check: stop rollout immediately on detection. Track authorized-login failures, payment errors/timeouts, and mobile reconnect failures; the owner must set and accept rate thresholds and observation windows before release.

**Mechanism:** Not supplied; no rehearsal evidence supplied. **Data reversibility/migrations:** Unknown; do not assume reverting binaries protects new writes. **Decision owner:** Unassigned.

The next useful step is to obtain exact-RC5 critical-flow and recovery evidence. Until then, keep the all-user release on hold.
