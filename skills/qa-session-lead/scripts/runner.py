"""Run reviewed command checks and assemble session records from observations."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time

from common import now, write_json
from diagnostics import collect_diagnostics
from planning import validate_plan
from records import unique_items, validate_record
from reporting import render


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
            elif meta['exit_code'] in check['oracle'].get('blocked_codes', []):
                result.update(outcome='blocked', subtype='dependency',
                              reason='Runner reported a missing prerequisite or skipped check')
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
