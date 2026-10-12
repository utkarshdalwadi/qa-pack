# Session record

Treat the template below as illustrative, not executed evidence. Write one immutable record per session to `.qa/sessions/<YYYY-MM-DD>-<slug>.md`. Add corrections in a later record so comparisons preserve history.

Use JSON between the Markdown front-matter delimiters. JSON is machine-readable with the Python standard library.

```markdown
---
{
  "schema_version": 2,
  "date": "2026-07-30",
  "build": "4.2.1-rc3",
  "environment": "staging",
  "mode": "mixed",
  "duration_minutes": 45,
  "charters": [
    {
      "id": "multi-actor",
      "outcome": "findings"
    },
    {
      "id": "settlement",
      "outcome": "blocked"
    }
  ],
  "source_runs": [
    {
      "producer": "qa-agent",
      "run_id": "20260730T094500Z"
    }
  ],
  "executions": [
    {
      "id": "remote-218",
      "charter_id": "multi-actor",
      "producer": "remote-runner",
      "status": "completed",
      "started_at": "2026-07-30T09:45:00Z",
      "completed_at": "2026-07-30T09:47:03Z"
    }
  ],
  "coverage": {
    "tested": [
      "JOB-START-GATE"
    ],
    "blocked": [
      "SETTLEMENT-FLOW"
    ],
    "not_reached": []
  },
  "results": [
    {
      "id": "JOB-START-GATE",
      "outcome": "fail",
      "severity": "S1",
      "layer": "backend",
      "provenance": "observed",
      "observed_at": "2026-07-30T09:47:03Z",
      "execution_id": "remote-218",
      "evidence": [
        {
          "kind": "trace",
          "ref": "artifacts/browser/remote-218/trace.zip",
          "redacted": true
        }
      ],
      "issue_id": "JOB-SINGLE-CHECKIN-ALLOWED",
      "scope": "api",
      "critical": true,
      "oracle": "Written spec requires both crew check-ins before job start"
    },
    {
      "id": "SETTLEMENT-FLOW",
      "outcome": "blocked",
      "subtype": "dependency",
      "reason": "Settlement sandbox unavailable",
      "scope": "api",
      "critical": true
    }
  ],
  "project": "Illustrative crew dispatch product",
  "inventory": [
    {
      "id": "JOB-START-GATE",
      "title": "Two-party check-in is required to start a job",
      "scope": "api",
      "critical": true
    },
    {
      "id": "SETTLEMENT-FLOW",
      "title": "Settlement primary flow",
      "scope": "api",
      "critical": true
    }
  ]
}
---

# Session — 2026-07-30 — RC3

## Covered

## Findings

## Blockers

## Inconclusive

## Not reached

## Notes for the next session
```

Rules:

- Use charter outcomes `pass`, `findings`, `blocked`, `inconclusive`, or `partial`.
- Use result outcomes `pass`, `fail`, `blocked`, or `inconclusive`.
- Use execution statuses `queued`, `running`, `completed`, `failed`, `blocked`, `timed_out`, or `cancelled`; execution completion is not itself a check outcome.
- Keep `coverage.not_reached` present even when empty. Use stable check IDs in coverage and declare inventory criticality and scope. Record blocked IDs separately from unattempted checks.
- Preserve separate `issue_id` and execution IDs so multiple checks can point to one defect without overwriting results.
- Attach an oracle and evidence to verified pass/fail results. Declare the shipping build separately when requesting a release recommendation.
- Preserve source run, execution, command, and artifact IDs when importing automated evidence.
- Use UTC timestamps when possible and record the timezone otherwise.
- Use evidence kinds `log`, `screenshot`, `video`, `trace`, `har`, `console`, `network`, `json`, `html`, or `other`.
- Redact secrets and personal data before saving evidence; set `redacted` honestly.
- Record dirty accounts or consumed test data in the narrative.
- Do not treat a finding absent from the next record as resolved. Verify it explicitly.

Compare records with:

```bash
python skills/qa-session-lead/scripts/diff_sessions.py OLD.md NEW.md
```


Validate JSON or Markdown with `python skills/qa-session-lead/scripts/qa.py validate RECORD`. For a machine report, use `qa.py report RECORD --target-build BUILD --out NEW_REPORT.md`. Legacy schema version 1 records remain readable; a release call needs a declared critical inventory and supporting evidence.
