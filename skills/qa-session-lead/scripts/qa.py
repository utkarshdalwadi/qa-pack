#!/usr/bin/env python3
"""Portable solo QA workbench: discover, plan, execute reviewed checks, report."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
from urllib.parse import quote, urlsplit
import shutil
import re
import signal
import subprocess
import sys
import time

from records import SCOPES, has_oracle, load_record, unique_items, validate_record
from diagnostics import collect_diagnostics, validate_diagnostic_specs
from evidence_audit import audit as audit_evidence, summary as evidence_summary
from junit_import import prepare_import as prepare_junit_import
from session_merge import merge_session

PRESETS = {'smoke', 'change', 'retest', 'acceptance', 'exploratory', 'release'}
SKIP = {'.git', '.qa', '.qa-agent', 'node_modules', '.venv', 'venv', '__pycache__', 'build', 'dist', 'bin', 'obj'}


class RunInterrupted(BaseException):
    def __init__(self, signum):
        self.signum = signum


def execute_cli(plan, out):
    """Let process cleanup run when a host stops the CLI with SIGTERM."""
    def interrupt(signum, _frame):
        raise RunInterrupted(signum)
    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        return execute(plan, out)
    finally:
        signal.signal(signal.SIGTERM, previous)


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def inventory(root):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('project root must exist')
    manifests, specs, tests = [], [], []
    inspected = 0
    truncated = False
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not Path(directory, d).is_symlink())
        for name in sorted(files):
            path = Path(directory, name)
            if path.is_symlink():
                continue
            inspected += 1
            if inspected > 20000:
                truncated = True
                break
            rel = str(path.relative_to(root))
            if name in ('package.json', 'pubspec.yaml', 'pyproject.toml', 'requirements.txt', 'pom.xml', 'go.mod', 'Cargo.toml') or path.suffix in ('.csproj', '.sln'):
                manifests.append(rel)
            if 'openapi' in name.lower() or 'swagger' in name.lower() or 'acceptance' in name.lower():
                specs.append(rel)
            if name.startswith('test_') or re_test_name(name):
                tests.append(rel)
        if truncated:
            break
    return {'schema_version': 1, 'root': str(root), 'discovered_at': now(), 'manifests': manifests,
            'specification_candidates': specs, 'test_candidates': tests[:500], 'scan_truncated': truncated,
            'test_list_truncated': len(tests) > 500,
            'available_executables': [x for x in ('python', 'python3', 'node', 'npm', 'dotnet', 'flutter', 'go', 'adb') if shutil.which(x)],
            'note': 'File presence is discovery evidence, not executed coverage. Inspect commands and criteria before running.'}


def re_test_name(name):
    return any(x in name for x in ('.test.', '.spec.', 'Tests.'))


def validate_profile(profile):
    if not isinstance(profile, dict) or type(profile.get('schema_version')) is not int or profile.get('schema_version') != 1:
        raise ValueError('profile requires schema_version 1')
    for key in ('project', 'build', 'environment'):
        if not isinstance(profile.get(key), str) or not profile[key].strip() or profile[key].lower().startswith('replace with'):
            raise ValueError(f'profile requires {key}')
    root = profile.get('root', '.')
    if not isinstance(root, str):
        raise ValueError('profile root must be a string')
    checks = unique_items(profile.get('checks', []), 'checks')
    if not checks:
        raise ValueError('profile needs at least one declared check')
    for item in checks.values():
        for name in ('title', 'oracle', 'scope'):
            if not item.get(name) or (name == 'oracle' and not has_oracle(item[name])):
                raise ValueError(f'{item["id"]}: requires {name}')
        if not isinstance(item['title'], str) or item['scope'] not in SCOPES:
            raise ValueError('check title and scope must be strings')
        if type(item.get('critical')) is not bool:
            raise ValueError(f'{item["id"]}: critical must be declared true or false')
        if item.get('method') not in ('command', 'browser', 'api', 'directed', 'external'):
            raise ValueError(f'{item["id"]}: invalid method')
        tags = item.get('tags', [])
        if not isinstance(tags, list) or any(x not in PRESETS for x in tags):
            raise ValueError('tags must use declared task presets')
        if item.get('severity_on_fail', 'S2') not in ('S1', 'S2', 'S3', 'S4'):
            raise ValueError('invalid severity_on_fail')
        if item.get('layer', 'undetermined') not in ('app', 'backend', 'portal', 'environment', 'data', 'undetermined'):
            raise ValueError('invalid layer')
        validate_diagnostic_specs(item.get('diagnostic_artifacts'))
        if item['method'] == 'command':
            argv = item.get('argv')
            if not isinstance(argv, list) or not argv or any(not isinstance(x, str) or not x for x in argv):
                raise ValueError('command requires nonempty argv strings; no shell string')
            if not isinstance(item['oracle'], dict) or item['oracle'].get('type') != 'exit_code':
                raise ValueError('command oracle requires type exit_code')
            code = item['oracle'].get('pass_code', 0)
            fails = item['oracle'].get('product_fail_codes', [])
            if type(code) is not int or not isinstance(fails, list) or any(type(x) is not int for x in fails) or code in fails:
                raise ValueError('oracle pass/failure exit codes must be distinct integers')
            timeout = item.get('timeout_seconds', 60)
            if type(timeout) not in (int, float) or not 0 < timeout <= 3600:
                raise ValueError('timeout_seconds must be greater than zero and at most 3600')
    return profile


def make_plan(profile, preset, budget):
    validate_profile(profile)
    if preset not in PRESETS or type(budget) not in (int, float) or not 0 < budget <= 86400:
        raise ValueError('invalid preset or time budget')
    root = Path(profile.get('root', '.')).resolve()
    if not root.is_dir():
        raise ValueError('profile root must exist')
    checks = []
    for original in profile['checks']:
        item = dict(original)
        item['selected'] = preset in item.get('tags', []) or preset == 'release'
        cwd = (root / item.get('cwd', '.')).resolve()
        if not cwd.is_relative_to(root) or not cwd.is_dir():
            raise ValueError(f'{item["id"]}: cwd must exist inside the project')
        item['cwd'] = str(cwd)
        checks.append(item)
    return {'schema_version': 1, 'created_at': now(), 'project': profile['project'], 'build': profile['build'],
            'environment': profile['environment'], 'root': str(root), 'preset': preset, 'budget_seconds': budget,
            'rollback': profile.get('rollback', {'verified': False, 'owner': 'unassigned'}), 'checks': checks,
            'warning': 'Presets filter declared tags; release selects all checks. Selected critical checks run first. Review argv, targets, credentials and side effects before execution. This runner is not a sandbox.'}


def validate_plan(plan):
    validate_profile(plan)
    budget = plan.get('budget_seconds')
    if type(budget) not in (int, float) or not 0 < budget <= 86400:
        raise ValueError('plan requires a valid budget_seconds')
    if plan.get('preset') not in PRESETS:
        raise ValueError('plan requires a valid preset')
    if not isinstance(plan.get('rollback'), dict) or type(plan['rollback'].get('verified')) is not bool:
        raise ValueError('plan requires rollback with explicit verified boolean')
    if not isinstance(plan.get('root'), str) or not plan['root']:
        raise ValueError('plan requires an explicit project root')
    root = Path(plan['root']).resolve()
    if not root.is_dir():
        raise ValueError('plan project root must exist')
    for item in plan['checks']:
        if type(item.get('selected')) is not bool:
            raise ValueError('plan check requires selected boolean')
        if not isinstance(item.get('cwd'), str):
            raise ValueError('plan check requires explicit cwd')
        cwd = Path(item['cwd']).resolve()
        if not cwd.is_relative_to(root) or not cwd.is_dir():
            raise ValueError('plan cwd must exist inside project root')
    return plan


def run_process(argv, cwd, timeout):
    """Keep output ephemeral. Store exit metadata only, not potentially sensitive logs."""
    start = time.monotonic()
    kwargs = {'cwd': cwd, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
    if os.name == 'posix':
        kwargs['start_new_session'] = True
    try:
        proc = subprocess.Popen(argv, **kwargs)
    except OSError:
        return {'status': 'unavailable', 'duration_seconds': round(time.monotonic() - start, 3)}
    try:
        code = proc.wait(timeout=timeout)
        return {'status': 'completed', 'exit_code': code, 'duration_seconds': round(time.monotonic() - start, 3)}
    except BaseException as error:
        if os.name == 'posix':
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            proc.kill()
        proc.wait()
        if not isinstance(error, subprocess.TimeoutExpired):
            raise
        return {'status': 'timed_out', 'duration_seconds': round(time.monotonic() - start, 3)}


def execute(plan, out):
    validate_plan(plan)
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    safe_plan = dict(plan)
    safe_plan['checks'] = [{k: v for k, v in c.items() if k != 'argv'} for c in plan['checks']]
    safe_plan['command_policy'] = 'argv omitted from the persisted snapshot; review the source plan'
    write_json(out / 'plan.json', safe_plan)
    write_json(out / 'checkpoints/0000.json', {**assemble(plan, []), 'execution_state': 'running'})
    started = now()
    deadline = time.monotonic() + plan['budget_seconds']
    results, not_reached, tested, blocked = [], [], [], []
    ordered = sorted(plan['checks'], key=lambda c: (not c['selected'], not c['critical']))
    for check in ordered:
        key = check['id']
        if not check['selected'] or time.monotonic() >= deadline:
            not_reached.append(key)
            continue
        result = {'id': key, 'title': check['title'], 'scope': check['scope'], 'critical': check['critical'],
                  'layer': check.get('layer', 'undetermined'), 'provenance': 'observed', 'observed_at': now(),
                  'oracle': check['oracle']}
        if check['method'] != 'command':
            result.update(outcome='blocked', subtype='dependency', reason=f'{check["method"]} check needs an agent tool or human observation; CLI cannot execute it')
            blocked.append(key)
        else:
            command_started = time.time()
            meta = run_process(check['argv'], check['cwd'], min(check.get('timeout_seconds', 60), max(0.001, deadline - time.monotonic())))
            artifact_name = hashlib.sha256(key.encode()).hexdigest()[:20] + '.json'
            artifact = 'evidence/' + artifact_name
            write_json(out / artifact, {'check_id': key, 'producer': 'qa-pack-command', 'observed_at': result['observed_at'],
                                        'redacted': True, 'output_policy': 'stdout and stderr were not captured; metadata only', **meta})
            result['evidence'] = [{
                'kind': 'json', 'ref': artifact, 'producer': 'qa-pack-command', 'redacted': True,
                'sha256': hashlib.sha256((out / artifact).read_bytes()).hexdigest(),
            }]
            if check.get('diagnostic_artifacts'):
                diagnostic = collect_diagnostics(check['diagnostic_artifacts'], project_root=plan['root'],
                    output_dir=out / 'evidence' / 'diagnostics' / artifact_name[:-5],
                    evidence_root=out, started_at=command_started)
                result['evidence'].extend(diagnostic['evidence'])
                result['diagnostics'] = diagnostic['diagnostics']
            if meta['status'] in ('unavailable', 'timed_out'):
                result.update(outcome='blocked', subtype='dependency', reason=meta['status'])
                blocked.append(key)
            elif meta['exit_code'] == check['oracle'].get('pass_code', 0):
                result.update(outcome='pass', reason='Declared command exit oracle satisfied; scope is limited to this check')
                tested.append(key)
            elif meta['exit_code'] in check['oracle'].get('product_fail_codes', []):
                result.update(outcome='fail', severity=check.get('severity_on_fail', 'S2'), reason='Declared product assertion failure exit code')
                tested.append(key)
            else:
                result.update(outcome='inconclusive', reason='Unexpected process exit; inspect environment and assertion evidence before attributing a product defect')
                tested.append(key)
        results.append(result)
        write_json(out / f'checkpoints/{len(results):04d}.json', {**assemble(plan, results), 'execution_state': 'running'})
    record = {'schema_version': 2, 'date': started[:10], 'started_at': started, 'completed_at': now(),
              'project': plan['project'], 'build': plan['build'], 'environment': plan['environment'], 'mode': 'driven',
              'preset': plan['preset'], 'execution_state': 'completed', 'inventory': [{k: c[k] for k in ('id', 'title', 'scope', 'critical')} for c in plan['checks']],
              'coverage': {'tested': tested, 'blocked': blocked, 'not_reached': not_reached},
              'rollback': plan['rollback'], 'results': results}
    validate_record(record)
    write_json(out / 'session.json', record)
    (out / 'session.md').write_text('---\n' + json.dumps(record, indent=2) + '\n---\n\n' + render(record), encoding='utf-8')
    return record


def assemble(plan, observations):
    """Normalize tool/human observations without inferring missing checks."""
    validate_plan(plan)
    if not isinstance(observations, list):
        raise ValueError('observations must be a result list')
    supplied = unique_items(observations, 'observations')
    known = {c['id']: c for c in plan['checks']}
    if not set(supplied).issubset(known):
        raise ValueError('observation IDs must be declared in plan')
    results = []
    for key, observation in supplied.items():
        check = known[key]
        if observation.get('provenance') not in ('observed', 'reported'):
            raise ValueError('tool or human observation provenance required; inferred outcomes cannot verify a check')
        if observation.get('outcome') in ('pass', 'fail') and not observation.get('evidence'):
            raise ValueError('pass/fail observations require evidence references')
        for field in ('scope', 'critical'):
            if field in observation and observation[field] != check[field]:
                raise ValueError('observation scope/critical status differs from plan')
        for field in ('build', 'environment'):
            if field in observation and observation[field] != plan[field]:
                raise ValueError(f'observation {field} differs from plan')
        if 'oracle' in observation and observation['oracle'] != check['oracle']:
            raise ValueError('observation oracle differs from plan')
        result = dict(observation)
        result.update(scope=check['scope'], critical=check['critical'], oracle=check['oracle'], title=check['title'])
        results.append(result)
    record = {'schema_version': 2, 'date': now()[:10], 'completed_at': now(), 'project': plan['project'],
              'build': plan['build'], 'environment': plan['environment'], 'mode': 'mixed',
              'inventory': [{k: c[k] for k in ('id', 'title', 'scope', 'critical')} for c in plan['checks']],
              'rollback': plan['rollback'], 'results': results,
              'coverage': {'tested': [r['id'] for r in results if r['outcome'] != 'blocked'],
                           'blocked': [r['id'] for r in results if r['outcome'] == 'blocked'],
                           'not_reached': [key for key in known if key not in supplied]}}
    return validate_record(record)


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
    if not critical or all(items[key].get('scope') in ('unit', 'build', 'lint', 'static') for key in critical):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    init = commands.add_parser('init'); init.add_argument('--out', required=True)
    discover = commands.add_parser('discover'); discover.add_argument('--root', default='.'); discover.add_argument('--out', required=True)
    plan = commands.add_parser('plan'); plan.add_argument('--profile', required=True); plan.add_argument('--preset', choices=sorted(PRESETS), default='smoke', help='Filter checks by matching tags; release selects all declared checks.'); plan.add_argument('--budget-seconds', type=float, default=600); plan.add_argument('--out', required=True)
    collect = commands.add_parser('assemble'); collect.add_argument('--plan', required=True); collect.add_argument('--results', required=True); collect.add_argument('--out', required=True); collect.add_argument('--base', help='Continue a completed session, replacing only blocked placeholders and retaining evidence/history.')
    run = commands.add_parser('run'); run.add_argument('--plan', required=True); run.add_argument('--out', required=True); run.add_argument('--execute-reviewed', action='store_true')
    report = commands.add_parser('report'); report.add_argument('record'); report.add_argument('--target-build', required=True); report.add_argument('--out', required=True)
    report.add_argument('--evidence-root', help='Existing common parent when auditing evidence from mixed or continued runs.')
    report.add_argument('--require-digests', action='store_true', help='Require a matching SHA-256 for every linked file.')
    report.add_argument('--review-card', action='store_true', help='Write a compact private review card with strictly audited links.')
    report.add_argument('--control', help='Include this recorded passing check as a comparison in the review card.')
    validate = commands.add_parser('validate'); validate.add_argument('record')
    audit = commands.add_parser('audit-evidence', help='Check local evidence without rerunning tests or uploading files.')
    audit.add_argument('record')
    audit.add_argument('--target-build', required=True)
    audit.add_argument('--evidence-root', help='Existing common parent for the record and its local evidence.')
    audit.add_argument('--require-digests', action='store_true', help='Require a matching SHA-256 for every linked file.')
    audit.add_argument('--out', help='Write detailed JSON to a new local file.')
    audit.add_argument('--github-summary', action='store_true', help='Append aggregate counts to GITHUB_STEP_SUMMARY.')
    junit = commands.add_parser('import-junit', help='Import reported JUnit cases into an evidence-backed QA session.')
    for flag in ('plan', 'mapping', 'source-build', 'source-environment', 'out'):
        junit.add_argument('--' + flag, required=True)
    junit.add_argument('--report', action='append', required=True, help='JUnit XML path; repeat for reports from the same build.')
    args = parser.parse_args()
    try:
        if args.action == 'init':
            write_json(args.out, read_json(Path(__file__).resolve().parents[1] / 'assets/profile.minimal.json'))
            print(f'Wrote {args.out}. Replace starter identity and expectations, then plan command checks or assemble host-tool observations.')
        elif args.action == 'discover':
            discovered = inventory(args.root)
            write_json(args.out, discovered)
            print(f'Wrote {args.out}: {len(discovered["manifests"])} manifests and {len(discovered["test_candidates"])} test candidates; inspect them before planning.')
        elif args.action == 'plan':
            planned = make_plan(read_json(args.profile), args.preset, args.budget_seconds)
            write_json(args.out, planned)
            print(f'Wrote {args.out}: {sum(c["selected"] for c in planned["checks"])} of {len(planned["checks"])} checks selected; critical selected checks execute first.')
        elif args.action == 'assemble':
            plan_data = read_json(args.plan)
            observations = read_json(args.results)
            validate_plan(plan_data)
            if args.base:
                output_root = Path(args.out).resolve().parent
                record = merge_session(plan_data, load_record(args.base), observations,
                    base_root=Path(args.base).resolve().parent,
                    incoming_root=output_root, output_root=output_root)
                record['source_records'][-1]['ref'] = os.path.relpath(Path(args.base).resolve(), output_root)
            else:
                record = assemble(plan_data, observations)
            write_json(args.out, record)
            print(f'Wrote {args.out}: {len(record["results"])} results; {len(record["coverage"]["not_reached"])} not reached.')
        elif args.action == 'run':
            if not args.execute_reviewed:
                raise ValueError('review the plan and supply --execute-reviewed; it can execute code and change state')
            record = execute_cli(read_json(args.plan), args.out)
            counts = {status: sum(r['outcome'] == status for r in record['results']) for status in ('pass', 'fail', 'blocked', 'inconclusive')}
            print(f'Wrote {args.out}/session.md: {counts}; {len(record["coverage"]["not_reached"])} not reached. Use host tools and assemble --base for blocked browser/API checks.')
            outcomes = {r['outcome'] for r in record['results']}
            return 1 if 'fail' in outcomes else 2 if outcomes & {'blocked', 'inconclusive'} or record['coverage']['not_reached'] else 0
        elif args.action == 'import-junit':
            plan_data = read_json(args.plan)
            validate_plan(plan_data)
            observations, snapshots, stats = prepare_junit_import(
                plan_data, report_paths=args.report, map_path=args.mapping,
                build=args.source_build, environment=args.source_environment)
            record = assemble(plan_data, observations)
            destination = Path(args.out)
            destination.mkdir(parents=True, exist_ok=False)
            for ref, content in snapshots.items():
                path = destination / ref
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(content)
            write_json(destination / 'observations.json', observations)
            write_json(destination / 'junit-import.json', stats)
            write_json(destination / 'session.json', record)
            print(f'Imported {len(observations)} mapped JUnit observations; '
                  f'{len(record["coverage"]["not_reached"])} declared checks not reached. '
                  'Review the record; successful import does not mean the tests passed.')
        elif args.action == 'audit-evidence':
            if args.github_summary and not os.environ.get('GITHUB_STEP_SUMMARY'):
                raise ValueError('--github-summary requires GITHUB_STEP_SUMMARY')
            result = audit_evidence(load_record(args.record), record_dir=Path(args.record).resolve().parent,
                                    target_build=args.target_build, evidence_root=args.evidence_root,
                                    require_digests=args.require_digests)
            if args.out:
                write_json(args.out, result)
            report_text = evidence_summary(result)
            if args.github_summary:
                with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a', encoding='utf-8') as stream:
                    stream.write(report_text + '\n')
            print(report_text, end='')
            return 1 if result['blocking_findings'] else 0
        elif args.action == 'validate':
            load_record(args.record)
            print('Valid record')
        else:
            record = load_record(args.record)
            record_dir = Path(args.record).resolve().parent
            if args.control is not None and not args.review_card:
                raise ValueError('--control requires --review-card')
            fingerprinted = any('sha256' in item for result in record.get('results', [])
                                for item in result.get('evidence', []))
            checked = (audit_evidence(record, record_dir=record_dir, target_build=args.target_build,
                                     evidence_root=args.evidence_root,
                                     require_digests=args.require_digests or args.review_card)
                       if fingerprinted or args.require_digests or args.evidence_root is not None
                       or args.review_card else None)
            display_dir = Path(args.out).resolve().parent
            text = (render_review(record, args.target_build, record_dir, display_dir, checked, args.control)
                    if args.review_card else render(record, args.target_build, record_dir, display_dir, checked))
            path = Path(args.out); path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('x', encoding='utf-8') as stream:
                stream.write(text)
            print(f'Wrote {args.out}. Declared-check gate only; complete the release review before shipping.')
        return 0
    except RunInterrupted as error:
        print('Terminated; process stopped. Preserve checkpoints and resume into a fresh run directory.', file=sys.stderr)
        return 128 + error.signum
    except KeyboardInterrupt:
        print('Interrupted; process stopped. Preserve checkpoints and resume into a fresh run directory.', file=sys.stderr)
        return 130
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    sys.exit(main())
