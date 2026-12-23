"""Release recommendations, declared-check gates and the Markdown review card."""
from __future__ import annotations

import html
import os
from pathlib import Path
import re
from urllib.parse import quote, urlsplit

from records import has_oracle, unique_items, validate_record


def recommendation(record, target_build, evidence_root=None):
    validate_record(record)
    if not record.get('results'):
        return 'GAP ASSESSMENT', ['No executed test evidence exists; complete the declared critical checks.']
    reasons = []
    if not isinstance(target_build, str) or not target_build.strip():
        raise ValueError('shipping build must be declared')
    if record.get('build') != target_build:
        reasons.append('Shipping build differs from tested build; verify the exact shipping artifact.')
    inv = record.get('inventory')
    if not isinstance(inv, list) or not inv:
        return ('HOLD' if reasons else 'GAP ASSESSMENT'), reasons or ['No declared check inventory; declare critical flows before a release call.']
    items = unique_items(inv, 'inventory')
    results = unique_items(record['results'], 'results')
    if not set(results).issubset(items):
        raise ValueError('result IDs must be in the declared inventory')
    critical = [x['id'] for x in inv if x.get('critical') is True]
    def supporting_only(scope):
        return scope in ('unit', 'build', 'lint', 'static') or scope.startswith('custom:')

    if not critical or all(supporting_only(items[key].get('scope', 'static')) for key in critical):
        return ('HOLD' if reasons else 'GAP ASSESSMENT'), reasons or ['No critical product checks declared; suite success alone does not establish release readiness.']
    if record.get('execution_state') in ('running', 'queued', 'cancelled', 'timed_out', 'failed', 'blocked'):
        reasons.append('Execution is not complete; resume missing checks and freeze a terminal record.')
    if any(e.get('status') in ('queued', 'running') for e in record.get('executions', [])):
        reasons.append('A declared source execution is still running; await its terminal result.')
    execution_ids = {e['id'] for e in record.get('executions', [])}
    for key in critical:
        if results.get(key, {}).get('outcome') != 'pass':
            reasons.append(f'Critical check {key} is not verified; execute it against its declared oracle.')
    for result in results.values():
        if result.get('outcome') in ('pass', 'fail') and result.get('provenance') not in ('observed', 'reported'):
            reasons.append(f'{result["id"]} lacks observed or reported provenance; verify its source.')
        if result.get('execution_id') is not None and result['execution_id'] not in execution_ids:
            reasons.append(f'{result["id"]} refers to an undeclared source execution; establish its terminal status.')
        if result.get('outcome') == 'fail' and not result.get('severity'):
            reasons.append(f'{result["id"]} has no failure severity; triage its impact before release review.')
        if result.get('outcome') == 'fail' and result.get('severity') == 'S1':
            reasons.append(f'S1 {result["id"]} remains open; fix or contain it and retest.')
        if result.get('outcome') in ('pass', 'fail') and (not result.get('evidence') or not has_oracle(result.get('oracle'))):
            reasons.append(f'{result["id"]} lacks oracle or evidence; attach supporting verification.')
        if evidence_root is not None:
            for artifact in result.get('evidence', []):
                ref = artifact['ref']
                if ref.startswith(('https://', 'http://', 'tool:', 'mcp:')) or not (Path(evidence_root) / ref.replace('\\', '/')).resolve().is_file():
                    reasons.append(f'{result["id"]} evidence cannot be inspected locally; materialize or verify the artifact before release review.')
        if any(x.get('redacted') is not True for x in result.get('evidence', [])):
            reasons.append(f'{result["id"]} evidence is not cleared for sharing; redact it.')
    if reasons:
        return 'HOLD', reasons
    pending = [key for key in items if results.get(key, {}).get('outcome') != 'pass']
    rollback = record.get('rollback', {})
    controls = []
    if pending:
        controls.append('Resolve or explicitly bound these noncritical gaps: ' + ', '.join(pending))
    if not isinstance(rollback, dict) or rollback.get('verified') is not True or not rollback.get('owner') or rollback.get('owner') == 'unassigned' or not rollback.get('trigger') or not rollback.get('mechanism'):
        controls.append('Name a rollback owner, observable trigger, and verified recovery mechanism.')
    if controls:
        return 'CONDITIONAL GO', controls
    return 'GO', ['All declared checks passed for this artifact and scope; use human release authority and declared rollback controls.']


def declared_gate(record, target_build, record_dir, evidence_check):
    verdict, reasons = recommendation(record, target_build, record_dir)
    if evidence_check and evidence_check['blocking_findings']:
        reasons = [] if verdict == 'GO' else reasons
        verdict = 'HOLD'
        reasons.append('Evidence audit needs review; run audit-evidence for the local details.')
    return verdict, reasons


def _review_text(value, limit=170):
    # Treat the record as data, never as Markdown, HTML or terminal controls.
    clean = ' '.join(''.join(char if char.isprintable() else ' ' for char in str(value)).split())
    if len(clean) > limit:
        clean = clean[:limit - 1] + '…'
    return re.sub(r'([\\`*_{}\[\]()#!|~:.@/])', r'\\\1', html.escape(clean, quote=False))


def _review_attachment(result, audit, record_dir, display_dir):
    rows = [row for row in audit['findings'] if row.get('check') == result['id']]
    if any(row['status'] in ('wrong_build', 'nonterminal_record') for row in audit['findings']):
        return 'Evidence link withheld: verify build and execution status first.'
    artifacts = result.get('evidence', [])
    matches = [row['attachment'] for row in rows if row['status'] == 'matched']
    if not matches:
        return 'No matching local attachment. Inspect the evidence audit.'
    if any(row['blocking'] for row in rows):
        return 'Evidence link withheld: check-specific evidence needs review.'
    matches = [n for n in matches if Path(artifacts[n - 1]['ref']).suffix.lower()
               in {'.json', '.txt', '.log', '.png', '.jpg', '.jpeg', '.webp'}]
    if not matches:
        return 'Matching attachments are not linked by this card; inspect them from the session.'
    # Prefer a retained diagnostic to command exit metadata, if both exist.
    slot = min(matches, key=lambda n: artifacts[n - 1].get('producer') == 'qa-pack-command')
    target = Path(os.path.abspath(record_dir / artifacts[slot - 1]['ref'].replace(chr(92), '/')))
    try:
        rel = Path(os.path.relpath(target, display_dir)).as_posix()
    except ValueError:
        return 'Matching attachment on another volume; open it from the session directory.'
    href = quote(rel if rel.startswith('../') else './' + rel, safe='/')
    return f'[Open matched attachment {slot}]({href})'


def render_review(record, target_build, record_dir, display_dir, audit, control_id=None):
    """Compact local review entry point; never infer actual behavior from file hashes."""
    verdict, reasons = declared_gate(record, target_build, record_dir, audit)
    results = record.get('results', [])
    inventory = {item['id']: item for item in record.get('inventory', [])}
    critical = lambda result: inventory.get(result['id'], result).get('critical') is True
    rank = {'fail': 0, 'blocked': 1, 'inconclusive': 2}
    candidates = [result for result in results if result['outcome'] in rank]
    focus = min(candidates, key=lambda r: (rank[r['outcome']], r.get('severity', 'S5'),
                                          not critical(r), r['id']), default=None)
    control = next((r for r in results if r['id'] == control_id and r['outcome'] == 'pass'), None)
    if control_id is not None and control is None:
        raise ValueError('--control must identify a recorded passing check')
    counts = ', '.join(f'{sum(r["outcome"] == state for r in results)} {state}'
                       for state in ('pass', 'fail', 'blocked', 'inconclusive'))
    not_reached = len(record.get('coverage', {}).get('not_reached', []))
    lines = ['# QA review card', '',
             f'**{verdict}** (declared checks only) · evidence audit: **{audit["status"]}**',
             f'Tested build: {_review_text(record.get("build", "unknown"))} · '
             f'Expected build: {_review_text(target_build)} · '
             f'Environment: {_review_text(record.get("environment", "unknown"))}',
             f'Recorded: {counts}, {not_reached} not reached.', '']
    if audit['blocking_findings']:
        lines.extend([f'{audit["blocking_findings"]} evidence finding(s) need review. '
                      'Links, when shown, establish matching bytes only.', ''])
    if focus:
        known = inventory.get(focus['id'], {})
        title = focus.get('title') or known.get('title')
        oracle = focus.get('oracle')
        criterion = [f'Criterion: {_review_text(oracle)}'] if isinstance(oracle, str) and oracle.strip() else []
        lines.extend([f'## First to review: {_review_text(focus["id"])} ({focus["outcome"]})',
                      *([_review_text(title)] if title else []), *criterion,
                      f'Recorded reason: {_review_text(focus.get("reason") or "Not recorded.")}',
                      _review_attachment(focus, audit, record_dir, display_dir), ''])
    elif not_reached or not results:
        lines.extend(['No recorded failure to replay; inspect unreached checks in the session.', ''])
    else:
        lines.extend(['No failed, blocked or inconclusive result recorded.', ''])
    if control:
        lines.extend([f'Passing comparison (selected by reviewer): {_review_text(control["id"])}',
                      _review_attachment(control, audit, record_dir, display_dir), ''])
    evidence_note = 'Evidence audit needs review; run audit-evidence for the local details.'
    note = evidence_note if audit['blocking_findings'] else reasons[0]
    lines.extend(['First gate note: ' + _review_text(note),
                  'Read the session and audit for full scope, expected and actual observations, and all gate reasons. '
                  'This card does not run checks or approve release.', ''])
    return '\n'.join(lines)


def render(record, target_build=None, evidence_root=None, display_root=None, evidence_check=None):
    validate_record(record)
    lines = ['# QA session', '', f'Build: {record.get("build", "unknown")} | Environment: {record.get("environment", "unknown")}', '',
             '## Results', '', '| Check | Scope | Outcome | Reason |', '|---|---|---|---|']
    def cell(x):
        return str(x).replace('|', '\\|').replace('\n', ' ')
    for item in record.get('results', []):
        lines.append('| ' + ' | '.join(cell(item.get(k, 'unknown')) for k in ('id', 'scope', 'outcome', 'reason')) + ' |')
    lines += ['', '## Evidence', '']
    for item in record.get('results', []):
        for artifact in item.get('evidence', []):
            ref = artifact['ref']
            if evidence_root is not None and display_root is not None and not (urlsplit(ref).scheme and not Path(ref).drive):
                source = (Path(evidence_root) / ref.replace('\\', '/')).resolve()
                try:
                    ref = os.path.relpath(source, Path(display_root).resolve())
                except ValueError:
                    ref = str(source)
            lines.append(f'- {cell(item["id"])}: {cell(artifact["kind"])} `{cell(ref)}`')
        for diagnostic in item.get('diagnostics', []):
            if diagnostic.get('status') != 'collected':
                lines.append(f'- {cell(item["id"])} diagnostic: {cell(diagnostic.get("status"))} — {cell(diagnostic.get("reason", ""))}')
    lines += ['', '## Coverage', '', 'Tested: ' + ', '.join(record.get('coverage', {}).get('tested', [])),
              'Blocked: ' + ', '.join(record.get('coverage', {}).get('blocked', [])),
              'Not reached: ' + ', '.join(record.get('coverage', {}).get('not_reached', [])), '',
              'Coverage is limited to declared checks. Unit/API results do not establish browser, mobile, accessibility, or security coverage.']
    if target_build is not None:
        verdict, reasons = declared_gate(record, target_build, evidence_root, evidence_check)
        lines += ['', '## Declared-check gate', '', '**' + verdict + '**', 'Release review pending: this gate evaluates the declared checks, not the complete product.', ''] + ['- ' + x for x in reasons]
        lines += ['', 'A recommendation does not deploy, approve risk, close tickets, or prove undiscovered product paths.']
    return '\n'.join(lines) + '\n'
