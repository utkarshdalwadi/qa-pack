# Daily task presets

| Preset | Inputs | Execute | Finish with |
|---|---|---|---|
| smoke | Exact build, target, critical inventory | Health/build identity, one critical happy path, safe failure, auth boundary | Compact outcomes and largest gap |
| change | Diff, requirements, affected roles | Changed behavior plus shared-dependency and neighboring regression checks | Check-to-change mapping and evidence |
| retest | Prior issue, old conditions, new build | Replay original failure; verify persistence and side effects; neighboring regressions | Verified fix or still-failing evidence |
| acceptance | Written criteria and running target | Criterion-by-criterion across relevant actors | Accepted, failed, blocked, decision needed |
| exploratory | Risk area and time budget | Charters varying data, sequence, concurrency, interruption | Findings, oracle gaps, next charter |
| release | Shipping artifact, inventory, prior results | Missing critical checks and unverified fixes first | Release recommendation with concrete conditions |

Default to a short smoke or the user's requested task, not an exhaustive matrix. Increase scope when a risk or discovered dependency justifies it. Time budget controls effort, never silently reduces the inventory. Use one question only when a missing fact prevents a useful next action; continue other checks while it is pending.
