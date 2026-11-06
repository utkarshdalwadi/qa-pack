"""Continue a completed mixed-tool session without replaying completed checks.

This module changes no files. Local evidence stays in its original location and
its references are rebased for the new record; callers must retain those files.
The CLI wrapper can add the exact source-record pathname to source references.
"""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from records import unique_items, validate_record


def _local_ref(ref, source_root, output_root):
    # Keep tool, HTTP and other URI references typed and intact. Windows drive
    # paths must not be mistaken for URI schemes when running on Windows.
    if urlsplit(ref).scheme and not Path(ref).drive:
        return ref
    source = (source_root / ref).resolve()
    if not source.is_file():
        raise ValueError(f'local evidence does not exist: {source}')
    try:
        return os.path.relpath(source, output_root)
    except ValueError:  # Different Windows volumes.
        return str(source)


def _rebase_result(result, source_root, output_root):
    result = copy.deepcopy(result)
    for artifact in result.get('evidence', []):
        artifact['ref'] = _local_ref(artifact['ref'], source_root, output_root)
    return result


def _matches_identity(value, expected, label):
    for field in ('project', 'build', 'environment'):
        if field in value and value[field] != expected[field]:
            raise ValueError(f'{label}: {field} differs from plan')


def _matches_check(value, check, label):
    for field in ('title', 'scope', 'critical', 'oracle'):
        if field in value and value[field] != check[field]:
            raise ValueError(f'{label}: {field} differs from plan')


def merge_session(plan, base, observations, *, base_root, incoming_root, output_root):
    """Return a new session; only BLOCKED results may be superseded.

    A retest of PASS, FAIL, or INCONCLUSIVE needs a separate session. Superseded
    blockers remain in result_history, and the source record is fingerprinted.
    The caller validates the executable plan before calling this function.
    """
    validate_record(base)
    checks = unique_items(plan.get('checks', []), 'plan checks')
    inventory = unique_items(base.get('inventory', []), 'base inventory')
    if not checks or set(checks) != set(inventory):
        raise ValueError('base inventory differs from plan')
    for field in ('project', 'build', 'environment'):
        if not plan.get(field) or base.get(field) != plan[field]:
            raise ValueError(f'base {field} differs from plan')
    for key, check in checks.items():
        _matches_check(inventory[key], check, f'base inventory {key}')
    if base.get('execution_state') not in (None, 'completed'):
        raise ValueError('base session execution must be completed')
    if any(e.get('status') in ('queued', 'running') for e in base.get('executions', [])):
        raise ValueError('base source execution is still queued or running')

    base_root, incoming_root, output_root = (
        Path(p).resolve() for p in (base_root, incoming_root, output_root))
    # Command sessions retain the plan snapshot. Compare expectations even for
    # not-reached checks whose result cannot yet carry an oracle.
    snapshot = base_root / 'plan.json'
    if snapshot.is_file():
        saved = json.loads(snapshot.read_text(encoding='utf-8'))
        _matches_identity(saved, plan, 'saved plan')
        saved_checks = unique_items(saved.get('checks', []), 'saved plan checks')
        if set(saved_checks) != set(checks):
            raise ValueError('saved plan inventory differs from plan')
        for key in checks:
            _matches_check(saved_checks[key], checks[key], f'saved plan {key}')

    original = unique_items(base.get('results', []), 'base results')
    supplied = unique_items(observations, 'observations')
    if not set(supplied).issubset(checks):
        raise ValueError('observation IDs must be declared in plan')
    for key, result in original.items():
        _matches_identity(result, plan, f'base result {key}')
        _matches_check(result, checks[key], f'base result {key}')
    for key, observation in supplied.items():
        if key in original and original[key]['outcome'] != 'blocked':
            raise ValueError(f'{key}: completed result cannot be replaced; use a separate retest session')
        _matches_identity(observation, plan, f'observation {key}')
        _matches_check(observation, checks[key], f'observation {key}')
        if observation.get('provenance') not in ('observed', 'reported'):
            raise ValueError('observation requires observed or reported provenance')
        if observation.get('outcome') in ('pass', 'fail') and not observation.get('evidence'):
            raise ValueError('pass/fail observations require evidence references')

    merged = copy.deepcopy(base)
    source_hash = hashlib.sha256(json.dumps(base, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    # Rebase preserved history as well as the current results on each merge.
    history = copy.deepcopy(base.get('result_history', []))
    for entry in history:
        entry['result'] = _rebase_result(entry['result'], base_root, output_root)
    results = {key: _rebase_result(value, base_root, output_root)
               for key, value in original.items()}
    for key, observation in supplied.items():
        if key in results:
            history.append({'id': key, 'reason': 'blocked result superseded by new observation',
                            'source_record_sha256': source_hash, 'result': results[key]})
        result = copy.deepcopy(observation)
        result.update({field: copy.deepcopy(checks[key][field])
                       for field in ('title', 'scope', 'critical', 'oracle')})
        results[key] = _rebase_result(result, incoming_root, output_root)
    merged['results'] = [results[key] for key in checks if key in results]
    merged['result_history'] = history
    for source in merged.get('source_records', []):
        if 'ref' in source:
            source['ref'] = _local_ref(source['ref'], base_root, output_root)
    merged.setdefault('source_records', []).append({'sha256': source_hash,
                                                   'project': base['project'],
                                                   'build': base['build'],
                                                   'environment': base['environment']})
    merged['mode'] = 'mixed'
    merged['completed_at'] = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    merged['execution_state'] = 'completed'
    merged['coverage'] = {
        'tested': [key for key in checks if key in results and results[key]['outcome'] != 'blocked'],
        'blocked': [key for key in checks if key in results and results[key]['outcome'] == 'blocked'],
        'not_reached': [key for key in checks if key not in results]}
    return validate_record(merged)
