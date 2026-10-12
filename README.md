<div align="center">

# QA Pack

### Test the product. Capture the evidence. Make the release call.

**Three portable Agent Skills for everyday product quality work.**

[Quick start](#quick-start) · [Everyday tasks](#everyday-tasks) · [How it works](#how-it-works) · [Improvement roadmap](docs/practical-review.md)

**Live QA** &nbsp; / &nbsp; **Reproducible issues** &nbsp; / &nbsp; **Release recommendations**

</div>

---

Turn “it seems broken” into a reproducible issue, “please check this build” into a focused QA session, and “can we ship?” into a recommendation backed by evidence.

QA Pack provides instructions, reference playbooks, templates, and a session comparison utility. Your agent supplies the tools; a human can operate devices or applications the agent cannot access. Start with one task and one skill. A project profile is optional.

## Pick your starting point

| Your task | Skill | What you get |
|---|---|---|
| Check a running feature or build | [`qa-session-lead`](skills/qa-session-lead/SKILL.md) | A focused session with findings, blockers, and coverage |
| Turn an observation into a useful bug report | [`qa-issue-report`](skills/qa-issue-report/SKILL.md) | Reproduction steps, impact, evidence, and honest unknowns |
| Assess a tested build before release | [`qa-release-call`](skills/qa-release-call/SKILL.md) | GO, CONDITIONAL GO, or HOLD, with reasons and next actions |

**Useful across the delivery team:** QA engineers, developers, business analysts, product managers, support engineers, and release or operations leads. Each role uses the same evidence discipline for a different task.

## Quick start

### 1. Get the repository

```bash
git clone https://github.com/utkarshdalwadi/qa-pack.git
cd qa-pack
```

The repository is currently private. Clone access requires your own authorized GitHub authentication. Do not put credentials in prompts or project profiles.

### 2. Install the skills

Copy the three skill folders into the project where you will use them. These commands use a POSIX shell, such as Bash or Git Bash:

**Codex:**

```bash
mkdir -p /path/to/your-project/.agents/skills
cp -R skills/qa-session-lead skills/qa-issue-report skills/qa-release-call \
  /path/to/your-project/.agents/skills/
```

**Claude Code:** use the same command with `.claude/skills/` as the destination.

On other shells, copy those folders using your file manager. Keep each skill's `SKILL.md`, references, assets, scripts, and metadata together. Open your agent in the target project so it can discover the installed skills.

<details>
<summary>Alternative: use a compatible skills CLI</summary>

From this clone, install one skill or all three:

```bash
npx skills add . --skill qa-session-lead
npx skills add . --skill qa-issue-report
npx skills add . --skill qa-release-call

# Install all three for Codex and Claude Code:
npx skills add . --skill '*' --agent codex claude-code -y --copy
```

These CLI flags were verified with `skills` 1.5.18 on 2026-08-04. They have not been reverified against newer releases in the October review. Direct GitHub installation depends on repository visibility and installer authentication; local installation avoids that dependency.

</details>

### 3. Try one real task

For the quickest start, give your agent an observation:

```text
Use qa-issue-report. On staging build RC4, I tapped Save on the profile
screen and saw no response. Draft a bug report from what I have told you.
Leave unsupported details unknown. Return Markdown.
```

Or run a small QA session:

```text
Use qa-session-lead. Help me smoke-test staging build RC4 for 10 minutes.
I will operate the browser. Check login, profile editing, and logout using
my test account. Guide me one action at a time and record untested areas.
```

For a release call, supply existing results and the exact shipping build:

```text
Use qa-release-call. Review the attached RC4 test results for a staged
rollout. Separate verified behavior, failures, blockers, and untested
areas. Give the recommendation, exit criteria, and rollback questions.
```

Use your host's explicit skill invocation syntax if it provides one. These examples do not require a tracker connection or a saved project profile.

## Everyday tasks

| Role | Example request | Best starting skill |
|---|---|---|
| QA engineer | “Retest the previous failures, then check the changed checkout flow.” | `qa-session-lead` |
| Developer | “Verify the fix under the original failure conditions on RC4.” | `qa-session-lead` |
| Support engineer | “Turn this customer observation into a ticket draft; redact personal details.” | `qa-issue-report` |
| Business analyst | “Guide me through these acceptance criteria in the running staging app.” | `qa-session-lead` |
| Product manager | “Summarize the tested build's release risks and unresolved decisions.” | `qa-release-call` |
| Release or operations lead | “Review the evidence for this rollout and define concrete rollback triggers.” | `qa-release-call` |

The pack covers quality work around a running product. It does not generate automated test suites, fix application code, supply a browser or mobile runner, or replace specialist security, accessibility, or load testing. Accessibility and performance checks are exploratory unless appropriate tools and scope are available.

## How it works

The workflow is **session → issue draft when needed → release recommendation**. Use any skill independently when you already have the required inputs.

Sessions support three operating modes:

| Mode | Who operates the product? | Typical use |
|---|---|---|
| DIRECTED | A human, one action at a time | Phones, hardware, SSO, or inaccessible applications |
| DRIVEN | The agent through available tools | Browser, API, logs, or shell access |
| MIXED | Both, with the source recorded | Cross-device and multi-role flows |

Every executed check has one outcome:

| Outcome | Meaning |
|---|---|
| PASS | Expected behavior was observed |
| FAIL | Observed behavior differs from the expected behavior and is attributable to the product |
| BLOCKED | The check could not run because of environment, access, data, build, or dependency problems |
| INCONCLUSIVE | The check ran, but evidence or expected behavior is insufficient for a conclusion |

**Not reached** is tracked separately. A skipped check, a successful tool launch, or a missing finding is not proof of success or resolution.

Facts are marked **OBSERVED**, **REPORTED**, or **INFERRED**. Suspected causes stay separate from reproduction steps. Release recommendations expose unknowns and give concrete unblock actions or conditions; a human retains the business decision.

<details>
<summary>Example of a compact session summary</summary>

**Illustrative only — this is not an executed test report.**

> **Mode:** DIRECTED · **Build:** RC4 · **Environment:** staging
>
> **PASS:** Login — tester reports successful access with the test account.
>
> **FAIL:** Profile save — tester reports that Save leaves the old name visible;
> the acceptance criterion requires the updated name after reload. Cause undetermined.
>
> **BLOCKED:** Notification delivery — sandbox service unavailable.
>
> **INCONCLUSIVE:** Session expiry — expected timeout is undocumented.
>
> **Not reached:** Checkout and mobile reconnect.
>
> **Next:** Capture the save response, draft the defect, and confirm the expiry criterion.

Actual records retain the applicable evidence references, provenance, and build details. An unrecorded step stays unknown.

</details>

## Make repeated sessions easier

`qa-session-lead` reads an optional `.qa/profile.yml` for environments, roles, devices, flows, and blockers. Start from the [full example profile](skills/qa-session-lead/assets/profile.example.yml); it demonstrates a two-person crew dispatch product. Replace the example data and remove irrelevant sections.

```bash
# Run from your target project; adjust the source path:
mkdir -p .qa
cp /path/to/qa-pack/skills/qa-session-lead/assets/profile.example.yml .qa/profile.yml
```

Keep secret references instead of secret values. The agent can continue with minimal context when a profile is absent. Local records are written to `.qa/sessions/` when recording is requested and the project is writable.

### Compare sessions

From the QA Pack clone:

```bash
python skills/qa-session-lead/scripts/diff_sessions.py OLD.md NEW.md
```

The utility compares result IDs, outcomes, severity, layer, subtype, and tested coverage. Missing results are explicitly not considered resolved.

**Known limitation:** the current session template uses schema version 2, while the utility only accepts version 1. Template-generated records cannot currently be compared without a compatibility fix. Parser validation also needs strengthening. See the [verified findings and roadmap](docs/practical-review.md#verified-findings). Do not discard provenance fields to work around the mismatch.

## Tools, evidence, and trackers

The skills can read useful evidence from `.qa-agent/runs/<run-id>/`: `test-matrix.json`, `command-results.json`, `bug-list.json`, `release-verdict.json`, and `artifacts.json`. They preserve available source IDs and reassess outcomes rather than blindly accepting an automated verdict. This is an artifact convention, not a bundled integration adapter.

A tracker must be connected and expose the required tools. Issue drafts work without one. External creates, updates, or posts require a user request or approval; a connected tracker alone does not authorize writes. Bulk issue creation requires review of the proposed list. Credentials and personal data must be redacted before saving or sharing evidence.

Use staging and synthetic data by default. Real payments, customer messages, destructive changes, and production mutations need explicit, scoped authorization.

## Compatibility and validation

The repository records these checks from **2026-08-04**. They are historical results, not a guarantee for current host versions:

| Surface | Recorded version | Recorded result |
|---|---|---|
| `skills` CLI | 1.5.18 | Found and copied all three skills; installed content hashes matched source |
| Codex CLI | 0.146.0 | Discovered project skills and invoked `qa-release-call` |
| Claude Code | 2.1.221 | Resolved `qa-release-call` and produced the expected release gate |
| Private GitHub installer | Bundled Codex installer | Installed all three using existing authorized credentials |

Other hosts, including Copilot, Cursor, Gemini CLI, OpenCode, and Antigravity, remain unverified.

Run the repository checks with Python:

```bash
python -m unittest discover -s tests -v
```

**Review on 2026-10-12:** all four existing tests passed. They check structure, evaluation fixture shape, and basic session diff behavior. Additional probes reproduced the comparison defects above; passing these tests does not establish reliable live QA performance.

The [stored evaluation summary](evals/results-2026-08-04.json) reports 29/29 skill-enabled assertions versus 18/29 baseline, with 8/8 routing cases. Raw transcripts and a repeatable behavioral evaluation runner are not included. Treat this as a small, recorded evaluation rather than a broad reliability claim.

<details>
<summary>Optional pinned structure validator</summary>

With Go installed, the existing documented validation command is:

```bash
go run github.com/agent-ecosystem/skill-validator/cmd/skill-validator@v0.5.0 check --only structure --strict --allow-dirs=agents,evals skills/
```

This optional external validator was not rerun in the October review. Structural checks do not replace behavioral evaluation.

</details>

## Roadmap and contributions

The next priorities are reliable session records, a minimal starter profile, complete worked examples, task-specific charters, and reproducible behavioral evaluations. The [practical review](docs/practical-review.md) explains the evidence, priority, and acceptance criteria for each recommendation.

When contributing, include a concrete user scenario, the affected skill, expected output, and an evaluation case where appropriate. Run the repository checks, and compare fresh-agent baseline responses with skill-enabled responses before a release. Generate release archives from a tagged revision.

Licensed under [MIT](LICENSE).
