# QA Pack

Three portable Agent Skills for running live QA, writing defensible issues, and making release recommendations from evidence.

Most testing skills generate automated tests or static test cases. QA Pack is for a product that is already running, including sessions where a human operates a mobile device, hardware, or an SSO-protected application while the agent directs and records the work.

## Skills

| Skill | Use it for |
|---|---|
| `qa-session-lead` | Run and record a risk-based live QA session |
| `qa-issue-report` | Turn an observation into a reproducible issue |
| `qa-release-call` | Recommend GO, CONDITIONAL GO, or HOLD from test evidence |

The skills share four disciplines:

- Classify checks as PASS, FAIL, BLOCKED, or INCONCLUSIVE.
- Separate OBSERVED and REPORTED facts from INFERRED conclusions.
- Treat unreached coverage as unknown risk, not success.
- Require explicit approval before external writes or irreversible testing.

## Install

From a local clone, install one or all skills with a compatible skills CLI:

```bash
npx skills add . --skill qa-session-lead
npx skills add . --skill qa-issue-report
npx skills add . --skill qa-release-call

# Or install all three for Codex and Claude Code:
npx skills add . --skill '*' --agent codex claude-code -y --copy
```

Alternatively, copy individual folders from `skills/` into `.agents/skills/` for Codex or `.claude/skills/` for Claude Code.

After the repository becomes public, install directly from GitHub:

```bash
npx skills add utkarshdalwadi/qa-pack --skill qa-session-lead
npx skills add utkarshdalwadi/qa-pack --skill qa-issue-report
npx skills add utkarshdalwadi/qa-pack --skill qa-release-call
```

### Verified compatibility

Tested on 2026-08-04:

| Surface | Version | Result |
|---|---|---|
| `skills` CLI | 1.5.18 | Found and copied all three skills from a local clone. Installed copies matched source SHA-256 hashes. |
| Codex CLI | 0.146.0 | Discovered `.agents/skills/` automatically and invoked `qa-release-call` from its description. |
| Claude Code | 2.1.221 | Resolved `.claude/skills/qa-release-call` and produced the expected release gate. |
| Private GitHub installer | Bundled Codex installer | Installed all three skills using existing, GitHub-path-scoped HTTPS credentials; normalized file contents matched the source. |

GitHub Copilot, Gemini CLI, OpenCode, Antigravity, Cursor, and other hosts remain unverified. A layout advertised by the `skills` CLI is not treated as a host-level compatibility claim here.

## Project profile

`qa-session-lead` can use an optional `.qa/profile.yml` containing environments, roles, accounts, devices, critical flows, blockers, and connector destinations. Start from `skills/qa-session-lead/assets/profile.example.yml`.

Profiles must contain secret references, never secret values. Keep production destructive actions, real payments, customer messages, and irreversible mutations out of scope unless the user gives explicit, scoped approval.

## Session history

Recorded sessions live in `.qa/sessions/`. Their Markdown front matter is JSON so the bundled diff script needs only Python's standard library:

```bash
python skills/qa-session-lead/scripts/diff_sessions.py OLD.md NEW.md
```

The script reports new or missing results, changed severity/layer/outcome, and coverage that disappeared. A result missing from a later run is not called resolved without verification.

## Automation artifact interoperability

The skills can consume evidence from an automation run stored under `.qa-agent/runs/<run-id>/`, including `test-matrix.json`, `command-results.json`, `bug-list.json`, `release-verdict.json`, and `artifacts.json`.

Preserve the source run, command, and artifact IDs. Treat an automation verdict as evidence, not authority: timed-out checks are incomplete, skipped checks are not passes, and sensitive logs or attachments must be redacted before they enter a session, issue, tracker, or release report.

## Development

Run all repository checks with:

```bash
python -m unittest discover -s tests -v
```

Each `skills/<name>/evals/evals.json` contains positive and negative trigger cases plus safety and output assertions. Compare fresh-agent baseline outputs with skill-enabled outputs before tagging a release; the repository tests validate the fixture structure but do not substitute for behavioral evaluation.

For an optional specification check, install Go and run the pinned validator without LLM scoring:

```bash
go run github.com/agent-ecosystem/skill-validator/cmd/skill-validator@v0.5.0 check --only structure --strict --allow-dirs=agents,evals skills/
```

Release archives should be generated from a tagged repository revision rather than maintained as hand-built ZIP files.

## Related work

- [Agentic QE](https://github.com/proffesor-for-testing/agentic-qe) covers broad automated quality engineering, risk analysis, and exploratory-testing techniques.
- [ScoutQA](https://github.com/github/awesome-copilot/tree/main/skills/scoutqa-test) demonstrates explicit execution tracking for asynchronous exploratory runs.
- [OpenAI Agents Python final release review](https://github.com/openai/openai-agents-python/tree/main/.agents/skills/final-release-review) uses deterministic release gates and evidence-backed unblock actions.
- [LambdaTest Agent Skills](https://github.com/LambdaTest/agent-skills) demonstrates repository-level validation and evaluation fixtures across a testing-skill catalog.

QA Pack stays smaller and tool-independent: its scope is live testing discipline, human-directed sessions, issue evidence, and release decisions.
