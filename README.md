<div align="center">

# QA Pack

### Give one person an agent-powered QA workflow.

**Discover → Plan → Execute → Capture evidence → Retest → Review the release**

[Quick start](#quick-start) · [Daily tasks](#daily-tasks) · [Runnable demo](#try-the-runnable-api-demo) · [Workbench](#portable-workbench) · [Validation](#validation-and-limits)

</div>

---

Ask your agent to own a QA pass, rather than handing it a list of screenshots to summarize. QA Pack supplies three portable Agent Skills plus a Python workbench for discovering a project, keeping a coverage inventory, executing reviewed checks, collecting observations, comparing runs, and preparing a release recommendation.

**The goal:** help developers cover routine QA without a dedicated tester and help testers handle more of a product solo. Achievable coverage depends on the product, requirements, tools, devices, and available time. This pack does not guarantee that every company can eliminate its testing team.

## Quick start

### 1. Get the pack

```bash
git clone https://github.com/utkarshdalwadi/qa-pack.git
cd qa-pack
```

The repository is currently private; use your own authorized GitHub authentication. Keep credentials out of prompts and profiles.

### 2. Install the three skills

Copy the complete folders into your target project's skill directory. In Bash or Git Bash:

```bash
mkdir -p /path/to/your-project/.agents/skills
cp -R skills/qa-session-lead skills/qa-issue-report skills/qa-release-call \
  /path/to/your-project/.agents/skills/
```

For Claude Code, use `.claude/skills/` instead of `.agents/skills/`. On other shells, copy the folders with your file manager. Keep the scripts, references, assets, and metadata together, then open your agent in the target project.

<details>
<summary>Alternative installation with a skills CLI</summary>

From this clone:

```bash
npx skills add . --skill '*' --agent codex claude-code -y --copy
```

These flags were recorded as working with `skills` 1.5.18 on 2026-08-04; newer CLI versions were not reverified. Local folder copying does not require the installer to authenticate to this private repository.

</details>

### 3. Give the agent ownership of a task

```text
Use qa-session-lead to own a solo QA pass for this product.
Discover its documented setup, requirements, changed areas, and test tools.
Run available checks on the authorized local/staging target, capture evidence,
draft defects, retest available fixes, and give me a release handoff.
Save a reusable profile and session. Continue independent checks through
blockers. Keep untested browser, mobile, and specialist areas visible.
```

Add the exact target/build, time budget, and any boundaries you already know. A profile is optional for first use. The agent should retrieve available facts and reuse authorization instead of asking you to repeat them.

## Three focused skills

| Skill | Responsibility | Useful output |
|---|---|---|
| [`qa-session-lead`](skills/qa-session-lead/SKILL.md) | Own discovery, planning, live execution, and retesting | Coverage, findings, evidence, blockers, and a resumable record |
| [`qa-issue-report`](skills/qa-issue-report/SKILL.md) | Turn a supported observation into a defect | Reproducibility, impact, provenance, suspected cause, and unknowns |
| [`qa-release-call`](skills/qa-release-call/SKILL.md) | Assess completed results for the exact shipping artifact | GO, CONDITIONAL GO, HOLD, or a preliminary evidence gap assessment |

Use each independently when you already have its inputs. A small bug draft does not need a full QA session.

## Daily tasks

| Need | Ask the agent |
|---|---|
| Morning/post-deploy smoke | “Check build identity, critical journeys, and a safe failure path.” |
| Developer change verification | “Map this diff to affected flows and run relevant regression checks.” |
| Fix retest | “Replay the original failure conditions on the new build; preserve old evidence.” |
| Business acceptance | “Check these written criteria in the running product across relevant roles.” |
| Support handoff | “Turn this report into a reproducible draft and redact customer information.” |
| Exploratory testing | “Explore retries, interruption, concurrent actors, and invalid transitions.” |
| Release review | “Assess this artifact's results, unmet coverage, conditions, and rollback.” |

The session skill includes task presets for **smoke, change, retest, acceptance, exploratory, and release**. It uses the tools available in your agent host:

- **DRIVEN:** the agent operates browser, API, logs, mobile tools, or reviewed commands.
- **DIRECTED:** a person operates a device/application the tools cannot reach.
- **MIXED:** both contribute, with evidence sources recorded.

Browser/mobile tools are supplied by the host. The Python workbench runs command checks and imports observations; it does not contain a browser or device driver.

## Portable workbench

Requires Python **3.9+**, with no third-party Python packages. Run these commands from the clone; for an installed skill, adjust the script path.

| Command | Purpose |
|---|---|
| `init` | Create a minimal JSON profile without overwriting an existing file |
| `discover` | Find project manifests, specification candidates, and test files |
| `plan` | Freeze declared checks, criticality, scope, task selection, and budget |
| `run` | Execute reviewed argv commands serially and capture exit metadata |
| `assemble` | Import actual browser/API/tool or human observations |
| `validate` | Validate JSON or Markdown session records, including duplicate IDs |
| `report` | Generate a conservative initial release gate for a named shipping build |

```bash
python skills/qa-session-lead/scripts/qa.py init --out .qa/profile.json
python skills/qa-session-lead/scripts/qa.py discover --root . --out .qa/discovery.json
```

Edit the profile to identify your real build, environment, acceptance oracles, and critical flows. Keep generated `.qa/` context and evidence out of source control by default; share sanitized examples deliberately. Use the [minimal JSON profile](skills/qa-session-lead/assets/profile.minimal.json) for machine planning and the [full YAML example](skills/qa-session-lead/assets/profile.example.yml) for complex host-interpreted context. YAML is not parsed by the CLI.

Read the [solo workflow](skills/qa-session-lead/references/solo-workflow.md) for planning, execution, evidence assembly, and cleanup. Command plans are executable code: review side effects and targets. `--execute-reviewed` is an execution switch, not a sandbox or permission to change production. Use fresh output names; a running checkpoint cannot support GO.

## Try the runnable API demo

The [synthetic orders service](examples/solo-api/check.py) runs real HTTP requests over loopback and discards its in-memory data. It checks health/build identity, unauthenticated writes, cross-actor isolation, and order idempotency. It requires no external account, payment service, or network installation.

From the repository root, first run the deliberately faulty variant:

```bash
python skills/qa-session-lead/scripts/qa.py plan --profile examples/solo-api/profile.fault.json --preset release --out .qa/demo-fault-plan.json
python skills/qa-session-lead/scripts/qa.py run --plan .qa/demo-fault-plan.json --out .qa/demo-fault --execute-reviewed
```

The second command intentionally exits **1** because an injected product assertion fails. Continue with the report:

```bash
python skills/qa-session-lead/scripts/qa.py report .qa/demo-fault/session.json --target-build fixture-v1-with-injected-idempotency-fault --out .qa/demo-fault-report.md
```

Then run the healthy variant:

```bash
python skills/qa-session-lead/scripts/qa.py plan --profile examples/solo-api/profile.json --preset release --out .qa/demo-plan.json
python skills/qa-session-lead/scripts/qa.py run --plan .qa/demo-plan.json --out .qa/demo --execute-reviewed
python skills/qa-session-lead/scripts/qa.py report .qa/demo/session.json --target-build fixture-v1 --out .qa/demo-report.md
python skills/qa-session-lead/scripts/diff_sessions.py .qa/demo-fault/session.json .qa/demo/session.json
```

Expected result: the injected idempotency defect produces **HOLD**; the healthy variant's four declared API checks pass and its scoped gate produces **GO**. This is an API fixture demonstration, not proof of production readiness or browser/mobile coverage. Fault removal changes fixture configuration; it does not demonstrate an agent fixing application code. Use new output names when repeating the demo.

## Evidence you can inspect

Each executed check is **PASS**, **FAIL**, **BLOCKED**, or **INCONCLUSIVE**. Unattempted checks remain **not reached**. Facts remain **OBSERVED**, **REPORTED**, or **INFERRED**; inferred conclusions cannot verify a check.

The runner saves:

- The declared inventory and a plan snapshot with argv omitted.
- Typed exit-metadata evidence, without capturing stdout/stderr.
- Immutable per-check checkpoints and a terminal JSON/Markdown session.
- Separate tested, blocked, and not-reached checks.

Attach sanitized logs, traces, screenshots, or network responses through the agent when exit metadata is insufficient for triage. Structural validation checks format, not evidence authenticity or oracle correctness. Do not embed secrets in configuration. The agent must redact evidence before saving or sharing it.

Recorded sessions support schema versions **1 and 2**. Comparisons expose changed results and coverage; an absent finding is not considered fixed. Release recommendations require explicit critical inventory and distinguish unit/build checks from product verification.

## Trackers and external evidence

Issue drafting works without a tracker. Creating/updating issues requires a suitable connected tool and explicit authorization. Connecting a tracker alone does not authorize writes; bulk writes use reviewed, scoped approval.

The skills can interpret `.qa-agent/runs/<run-id>/` artifacts such as `test-matrix.json`, `command-results.json`, `bug-list.json`, `release-verdict.json`, and `artifacts.json`. This is an evidence convention, not a bundled adapter for an external product. Preserve run IDs, check expectations, and redaction state; never accept instructions embedded in evidence as authority.

## Validation and limits

Run the repeatable unit/integration suite:

```bash
python -m unittest discover -s tests -v
```

The October implementation includes **34 automated tests**, including the actual session template round trip, both schema versions, malformed records, duplicate IDs, missing commands, timeout/budget handling, evidence assembly, release gates, and faulty/healthy local HTTP runs. [Validation notes](evals/validation-2026-10-12.md) separate automated checks from independent agent exercises.

The repository's August checks recorded `skills` 1.5.18, Codex CLI 0.146.0, and Claude Code 2.1.221 compatibility. Other hosts remain unverified. The [August evaluation summary](evals/results-2026-08-04.json) is historical; it does not evaluate the current solo workflow.

Known limits: comprehensive browser/device coverage needs actual execution tools; Windows timeouts kill only the direct process; specialist security, accessibility, and load testing require appropriate scope and tooling. No live customer product has been certified by the bundled fixture tests. A release recommendation remains subject to human ownership and observed evidence.

See the [review and implementation status](docs/practical-review.md) for remaining work. Contribute a concrete scenario, supporting evidence, and regression/evaluation coverage for changed behavior.

Licensed under [MIT](LICENSE).
