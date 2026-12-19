# Audit a QA evidence handoff

Use this when reviewing a saved session on another machine or in CI. The command reads the session and its existing evidence. It does not repeat checks, download remote evidence, upload artifacts, or update the session.

```bash
python skills/qa-session-lead/scripts/qa.py audit-evidence .qa/demo/session.json \
  --target-build fixture-v1 --require-digests --out .qa/evidence-audit.json
```

Use the expected build from your release or CI metadata, not by copying whatever the session claims.

- **0:** The supplied evidence passed the chosen checks. This is not a product GO.
- **1:** Evidence needs review, such as for a wrong build, no recorded pass/fail result, missing attachment, external reference, inaccessible or unsafe path, changed digest, or missing digest in strict mode.
- **2:** The invocation or record could not be validated, or requested output could not be written.

The normal `report` command also holds the declared-check gate when a session with recorded digests fails the audit. The written report still exits 0 if written successfully; use `audit-evidence` for an evidence-specific CI exit code. Older reports without digests retain their previous behavior unless you pass `--require-digests` or `--evidence-root`. Without strict mode, an existing legacy attachment without a digest is explicitly counted as presence-only. New command metadata and optional sanitized diagnostics carry digests from their producer. Browser/manual attachments can include a producer-captured `sha256` (64 hex characters); only attach approved, sanitized files. A digest first calculated at review time cannot establish what the producer recorded. Matching bytes do not authenticate who produced them or prove what actually happened.

Relative references default to the record's directory. For a mixed session which refers to a previous run, use `--evidence-root .qa` to set the common containing directory. Absolute paths, symlinks/reparse points, and paths outside that directory are not audited. Audit a stable local copy, not a directory another process is editing. The command has per-file and per-session read limits of 64 MiB and 256 MiB. It respects recorded sharing flags but does not inspect files for personal data or secrets. The optional JSON report contains check IDs; keep it private unless individually reviewed.

## Start with a review card

Generate a short, local Markdown report separately from the detailed report:

```bash
python skills/qa-session-lead/scripts/qa.py report .qa/demo/session.json \
  --target-build fixture-v1 --review-card --out .qa/review-card.md
```

It puts the declared-check gate and evidence audit first, counts unreached checks, and highlights one recorded result (failure before blocked or inconclusive, then severity and criticality). Add `--control CHECK_ID` only when you have identified a relevant recorded passing comparison. The card does not assume a pass is a useful control.

Card links always require producer-recorded matching digests. The card prefers a retained diagnostic to exit metadata, only links approved local paths with supported text/image extensions, and withholds links for the wrong build, a nonterminal session, or any audit issue for that check. Use the normal report and detailed audit to inspect other paths and all reasons. Open the card in a local Markdown viewer that supports relative file links. Keep it and its evidence together and private; the card is not a redactor or a GitHub summary. Report exit 0 means the card was written, not that checks passed.

## Optional GitHub Actions summary

Add this after your existing QA steps in a trusted workflow. Check out QA Pack into the job as an authorized dependency and arrange for the session and its reviewed evidence to exist first. Choose the shipping build from the workflow's own source of truth; the commit SHA below is suitable only when your QA session uses that same SHA as its build ID.

```yaml
permissions:
  contents: read

# Inside the existing job's steps:
- name: Audit QA handoff
  if: ${{ !cancelled() }}
  env:
    EXPECTED_BUILD: ${{ github.sha }}
  run: >-
    python skills/qa-session-lead/scripts/qa.py audit-evidence .qa/current/session.json
    --target-build "$EXPECTED_BUILD" --require-digests --github-summary
```

The summary uses [GitHub's step summary](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands#adding-a-job-summary) and contains only aggregate counts. No token scope beyond what your existing checkout requires, API key, artifact upload, or Pages deployment is added. This example assumes a Bash-compatible runner. No workflow is enabled by this documentation. Private GitHub-hosted runners consume your [included allowance](https://docs.github.com/en/actions/concepts/billing-and-usage); the same audit runs locally with Python and no dependencies.
