# QA Pack

Give your coding agent a repeatable way to check a change, record what happened, and hand off defects or release evidence.

Start with a short smoke test or fix retest. The skills use your agent's existing browser, terminal, and API tools. An optional Python workbench keeps structured plans and session records; it does not supply browser or mobile drivers.

## Choose a target

The workflow catalog that builds a prompt for your stack now lives in the separate `qa-pack-site` repository. QA Pack can use any reviewed command-line runner and accept observations from other tools or operators. See [target guidance](skills/qa-session-lead/references/targets.md) for stack discovery, custom scopes, skip codes and required drivers.

Try a Python SQLite rollback and a Node.js worker redelivery check from the repository root. Inspect [the profile](examples/mixed/profile.json) and its two local fixtures first. The external broker check intentionally remains blocked until a real broker is verified.

```bash
python skills/qa-session-lead/scripts/qa.py plan --profile examples/mixed/profile.json --preset release --out .qa/mixed-plan.json
python skills/qa-session-lead/scripts/qa.py run --plan .qa/mixed-plan.json --execute-reviewed --out .qa/mixed
python skills/qa-session-lead/scripts/qa.py report .qa/mixed/session.json --target-build mixed-v1 --review-card --out .qa/mixed/card.md
```

## Start in your project

Clone this repository with authorized GitHub access. From the checkout, preview and then apply a local installation:

```bash
python tools/install.py --project "/path/to/your-project" --agent codex
python tools/install.py --project "/path/to/your-project" --agent codex --apply
```

Use `claude-code` or `opencode` to target those agents. The [install guide](docs/install.md) covers Windows paths, selected skills, and how the installer handles existing files. Add `.qa/` and `.qa-agent/` to the target project's `.gitignore` before saving evidence. Keep credentials out of prompts and profiles.

Open your agent in the target project and ask:

```text
Use qa-session-lead for a 10-minute smoke check of this project's local build.
Read its setup instructions, run available checks, and verify the main user
journey where tools allow. Return the tested build, evidence, defects,
untested areas, and next action. Save the session.
```

Add the target/build and any boundaries you already know. You do not need a profile for the first task. The agent should retrieve available facts, reuse scoped authorization, and continue independent checks through blockers.

## What you should receive

A useful result names the tested build and environment, checks performed, supporting evidence, defects, blockers, and work not reached. For example:

```text
Build: checkout-rc7 | Environment: local
Verified: sign-in; create order; unauthenticated write rejected
Failed: retrying an order creates a second order — evidence attached
Not reached: mobile checkout; payment-provider outage
Next: fix duplicate creation, then replay the same retry conditions
```

This is an illustrative handoff, not executed evidence. A passing suite alone does not verify the product's user journeys.

## Choose a task

| Need | Skill | Example request |
|---|---|---|
| Smoke, change verification, acceptance, exploration, or fix retest | [qa-session-lead](skills/qa-session-lead/SKILL.md) | “Verify this change and its affected flows in 20 minutes.” |
| Reproducible defect handoff | [qa-issue-report](skills/qa-issue-report/SKILL.md) | “Draft a bug from this observation; keep unknowns explicit.” |
| Assess completed release evidence | [qa-release-call](skills/qa-release-call/SKILL.md) | “Review these results for this shipping build and identify remaining conditions.” |

A bug draft does not require a full session. Issue drafting works without a tracker; external writes require an appropriate connected tool and your explicit request. Release calls are recommendations for the declared scope, with human release ownership.

## Stop unchecked "done" claims

In Claude Code, the optional [done gate](docs/done-gate.md) is a Stop hook that holds back a final "done", "fixed" or "tests pass" message unless a QA session record from this turn validates, passes its evidence audit and has no failed checks.

## Verify a QA handoff

Open a [compact review card](docs/evidence-audit.md#start-with-a-review-card) to see the first finding and its matched local evidence before the full matrix. Run the [evidence audit](docs/evidence-audit.md) against a saved session and the expected build. It distinguishes missing or changed evidence from files merely present, and can produce a counts-only GitHub Actions summary. [Import JUnit results](docs/junit-import.md) to start from tests you already run instead of rewriting them. Read the [market scan and roadmap](docs/product-direction-2026-12-19.md) for the product priorities.

## Try the workbench

The [optional workbench guide](docs/usage.md) includes a runnable faulty/healthy HTTP demo, JSON profiles, command checks, browser observations, comparisons, and historical compatibility notes. It requires Python 3.9+ and no third-party Python packages.

Browser/device coverage requires actual execution tools or human observations. Specialist security, accessibility, and load testing require suitable scope and tooling. The bundled synthetic fixture establishes no live product's readiness.

Run the repository checks with:

```bash
python -m unittest discover -s tests -v
```

The [product direction](docs/product-direction-2026-12-19.md) is the current roadmap. The December pilot notes are in [evals/](evals/). Earlier reviews, validation notes and agent exercises are in the repository history before 2026-12-22.

Licensed under [MIT](LICENSE).
