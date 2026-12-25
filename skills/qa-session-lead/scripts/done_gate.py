#!/usr/bin/env python3
"""Claude Code Stop hook: hold back a "done" or "tests pass" claim that has no QA evidence behind it.

When the agent's final message says the work is done, fixed, working or passing, the hook
looks for a QA session record (``.qa/**/session.json``) saved since the user's last prompt.
The claim stands only if such a record validates, its evidence audit passes for the record's
build, and it holds no failed checks. Otherwise the hook exits 2, which sends the reason back
to the agent so it can run the checks or say plainly that the claim is unverified.

Register it in ``.claude/settings.json``:

    {"hooks": {"Stop": [{"hooks": [{"type": "command",
      "command": "python3 \\"$CLAUDE_PROJECT_DIR/.claude/skills/qa-session-lead/scripts/done_gate.py\\""}]}]}}

The hook reads only the transcript and local files, never runs project code and never edits
anything. It is a nudge, not a proof: a record shows what was checked, not that the claim is true.
"""
from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys

CLAIMS = [
    r"\ball (?:the )?(?:\w+ )?tests? (?:now )?pass",
    r"\btests? (?:are |now )?(?:all )?(?:passing|pass|green)\b",
    r"\b(?:it|this|everything|the (?:app|build|fix|feature)) (?:now )?works\b",
    r"\b(?:fixed|resolved) (?:it|the (?:bug|issue|problem))\b",
    r"\b(?:is|are|it's|everything's|all) (?:now )?(?:fixed|done|working|verified)\b",
    r"\bready to (?:ship|merge|release|deploy)\b",
    r"\b(?:verified|confirmed) (?:that )?(?:it|the fix|everything) works\b",
]
HEDGES = [
    r"\bunverified\b", r"\bnot (?:yet )?(?:verified|tested|run)\b", r"\buntested\b",
    r"\bhaven't (?:run|tested|verified)\b", r"\bcould not (?:run|test|verify)\b", r"\bcouldn't (?:run|test|verify)\b",
]
QA_SCRIPT = Path(__file__).resolve().with_name('qa.py')


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return '\n'.join(part.get('text', '') for part in content if isinstance(part, dict) and part.get('type') == 'text')
    return ''


def _when(entry):
    stamp = entry.get('timestamp')
    if not isinstance(stamp, str):
        return None
    try:
        return datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp()
    except ValueError:
        return None


def read_transcript(path):
    """Return (last assistant text, time of the last user prompt) from a Claude Code transcript."""
    last_text, prompt_time = '', None
    with open(path, encoding='utf-8') as stream:
        for line in stream:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            message = entry.get('message') if isinstance(entry.get('message'), dict) else {}
            content = message.get('content')
            if entry.get('type') == 'user':
                is_tool_result = isinstance(content, list) and any(
                    isinstance(p, dict) and p.get('type') == 'tool_result' for p in content)
                if not is_tool_result and _text(content).strip():
                    prompt_time = _when(entry)
                    last_text = ''
            elif entry.get('type') == 'assistant':
                text = _text(content)
                if text.strip():
                    last_text = text
    return last_text, prompt_time


def claims_done(text):
    lowered = text.lower()
    if any(re.search(p, lowered) for p in HEDGES):
        return None
    for pattern in CLAIMS:
        found = re.search(pattern, lowered)
        if found:
            return found.group(0)
    return None


def fresh_records(project, since):
    root = Path(project) / '.qa'
    if not root.is_dir():
        return []
    records = [p for p in root.rglob('session*.json') if p.is_file() and (since is None or p.stat().st_mtime >= since - 1)]
    return sorted(records, key=lambda p: p.stat().st_mtime, reverse=True)


def check_record(path):
    """Return None if the record supports a done claim, else the reason it doesn't."""
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return 'it could not be read as JSON'
    if not isinstance(record, dict) or not isinstance(record.get('results'), list):
        return 'it is not a QA session record'
    run = lambda *args: subprocess.run([sys.executable, str(QA_SCRIPT), *args], capture_output=True, text=True, timeout=60)
    if run('validate', str(path)).returncode != 0:
        return 'it does not validate'
    build = record.get('build')
    if not isinstance(build, str) or run('audit-evidence', str(path), '--target-build', build).returncode != 0:
        return 'its evidence audit needs review'
    failed = [r.get('id') for r in record['results'] if isinstance(r, dict) and r.get('outcome') == 'fail']
    if failed:
        return f"it records {len(failed)} failed check(s): {', '.join(map(str, failed[:5]))}"
    return None


def decide(hook_input, project):
    if hook_input.get('stop_hook_active'):
        return None  # already blocked once this turn; don't loop
    transcript = hook_input.get('transcript_path')
    if not transcript or not os.path.isfile(transcript):
        return None
    text, since = read_transcript(transcript)
    claim = claims_done(text)
    if not claim:
        return None
    records = fresh_records(project, since)
    if not records:
        return (f'QA done gate: you said "{claim}", but no QA session record was saved since the last prompt. '
                'Run the checks and save a session (qa.py run or assemble), or tell the user plainly that the claim is unverified.')
    reasons = []
    for path in records[:3]:
        reason = check_record(path)
        if reason is None:
            return None
        reasons.append(f'{path.relative_to(project)}: {reason}')
    return (f'QA done gate: you said "{claim}", but the newest QA session record does not support it ('
            + '; '.join(reasons) + '). Fix and recheck, or tell the user what is still failing or unverified.')


def main():
    try:
        hook_input = json.load(sys.stdin)
    except ValueError:
        return 0
    project = os.environ.get('CLAUDE_PROJECT_DIR') or hook_input.get('cwd') or os.getcwd()
    reason = decide(hook_input if isinstance(hook_input, dict) else {}, Path(project))
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
