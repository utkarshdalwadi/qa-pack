# Session playbooks

Turn the relevant playbook into a time-boxed charter. Do not execute irreversible variants without approval.

## Smoke

- Verify build identity and environment.
- Exercise one successful critical path.
- Exercise one safe failure path.
- Confirm logs or visible errors identify the failure.

## Authentication and permissions

- Compare fresh, expired, logged-out, and recovered sessions.
- Attempt the same action through the UI and direct API when authorized.
- Compare two roles against the same record.
- Check that revoked access stops working without reinstall or restart.

## State transitions and idempotency

- Repeat submit after timeout.
- Double-activate the final control.
- Send transitions in the wrong order.
- Retry after client restart.
- Verify one side effect and one audit event.

## Offline and reconnect

- Disconnect before, during, and after the write.
- Restart the client while work is queued.
- Change the same record from two clients.
- Reconnect each client in both orders.
- Verify convergence and preservation of unsent work.

## Multi-actor flow

- Run actor A then B, then B then A.
- Act simultaneously.
- Omit one actor indefinitely.
- Abandon after the first actor commits.
- Interrupt an ownership handoff and verify exactly one owner remains.

## Integration failure

- Simulate timeout, malformed response, and duplicate callback when safe.
- Verify retries are bounded and idempotent.
- Verify the primary flow degrades clearly or stops safely.

## Regression sweep

- Select the exact prior session or automation run ID; do not rely on an ambiguous "latest" after execution starts.
- Re-run previously failed or timed-out issue IDs first. A skipped check was never verified.
- Preserve the original environment, role, data shape, and entry point while deliberately testing the exact replacement build. Identify both the original and replacement artifacts; do not require the old failing build to equal the fixed candidate.
- Call a finding fixed only after reproducing the old failure conditions and observing the expected result.
- Record changed setup separately from changed product behavior.

