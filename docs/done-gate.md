# Done gate for Claude Code

Coding agents often say work is done, fixed or passing when nothing was checked. The done gate is a Claude Code Stop hook that holds back that kind of claim unless a QA session record backs it.

## What it does

When the agent finishes a turn, the hook reads its final message. If the message says the work is done, fixed, working, passing or ready to merge, the hook looks under `.qa/` for a session record saved since your last prompt. The claim stands only if that record:

- validates (`qa.py validate`),
- passes the evidence audit for its own build (`qa.py audit-evidence`), so no evidence file is missing or edited, and
- has no failed checks.

Otherwise the hook exits with code 2. Claude Code shows the reason to the agent, which then has to run the checks and save a session, or tell you plainly that the claim is unverified. A message that already says the work is unverified or untested passes through. The hook blocks at most once per turn, so it can't trap the agent in a loop.

It reads only the transcript and local files. It never runs project code and never changes anything. It is a nudge, not a proof: a record shows what was checked, not that the claim is true.

## Turn it on

Install the skills (the installer copies `done_gate.py` with `qa-session-lead`), then add this to the project's `.claude/settings.json`:

```json
{
  "hooks": {
    "Stop": [
      {"hooks": [{"type": "command",
        "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/skills/qa-session-lead/scripts/done_gate.py\""}]}
    ]
  }
}
```

Merge it with any hooks you already have. To turn the gate off, remove the entry.

## Limits

- Claims are spotted with a short list of English phrases, so a claim worded another way can slip through, and a sentence that only mentions "fixed" can be stopped. A stopped agent can always answer that the claim is unverified.
- The record only has to be newer than your last prompt; the hook does not check that it covers the change the agent made.
- Only Claude Code has Stop hooks today. Codex and OpenCode users can run the same check by hand: `python3 done_gate.py < hook-input.json`.
