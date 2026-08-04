# Session record

Write one immutable record per session to `.qa/sessions/<YYYY-MM-DD>-<slug>.md`. Add corrections in a later record so comparisons preserve history.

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
    {"id": "smoke", "outcome": "pass"},
    {"id": "multi-actor", "outcome": "findings"}
  ],
  "source_runs": [
    {"producer": "qa-agent", "run_id": "20260730T094500Z"}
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
    "tested": ["auth", "job-start"],
    "not_reached": ["settlement"]
  },
  "results": [
    {
      "id": "JOB-SINGLE-CHECKIN-ALLOWED",
      "outcome": "fail",
      "severity": "S1",
      "layer": "backend",
      "provenance": "observed",
      "observed_at": "2026-07-30T09:47:03Z",
      "execution_id": "remote-218",
      "evidence": [
        {"kind": "trace", "ref": "artifacts/browser/remote-218/trace.zip", "redacted": true}
      ]
    },
    {
      "id": "SETTLEMENT-SANDBOX-DOWN",
      "outcome": "blocked",
      "subtype": "dependency"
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
- Keep `coverage.not_reached` present even when empty.
- Preserve source run, execution, command, and artifact IDs when importing automated evidence.
- Use UTC timestamps when possible and record the timezone otherwise.
- Use evidence kinds `log`, `screenshot`, `video`, `trace`, `har`, `console`, `network`, `json`, `html`, or `other`.
- Redact secrets and personal data before saving evidence; set `redacted` honestly.
- Record dirty accounts or consumed test data in the narrative.
- Do not treat a finding absent from the next record as resolved. Verify it explicitly.

Compare records with:

```bash
python scripts/diff_sessions.py OLD.md NEW.md
```
