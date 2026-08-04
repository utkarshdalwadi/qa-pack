# Release recommendation template

Keep the main recommendation to one screen when possible.

```markdown
# Release recommendation — <build>

## Call

**<GO | CONDITIONAL GO | HOLD>** — <strongest reason>

**Release target:** <destination and rollout>
**Evidence:** <session records, CI, targeted checks>
**Evidence runs:** <exact automation or session run IDs>

## Verified

<critical flows and fixes observed working>

## Findings

| Finding | Evidence | Impact | Action | Exit criterion |
|---|---|---|---|---|

## Unknown risk

**Blocked or inconclusive:** <checks and why>
**Not reached:** <areas and why>

## Conditions

| Condition | Owner | Pass threshold | Deadline |
|---|---|---|---|

## Rollback

**Trigger:** <metric, threshold, window>
**Mechanism:** <how>
**Data reversibility:** <safe, migration required, or unknown>
**Decision owner:** <name or role>

## Post-release watch

<specific metrics and affected flows>
```

Omit `Conditions` for an unconditional GO. A HOLD report must include the smallest concrete unblock actions and their exit criteria.
