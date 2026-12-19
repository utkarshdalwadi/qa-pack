"""Validate portable QA records. No third-party dependencies."""
from __future__ import annotations
import json
import re
from pathlib import Path

OUTCOMES = {'pass', 'fail', 'blocked', 'inconclusive'}
LAYERS = {'app', 'backend', 'portal', 'environment', 'data', 'undetermined'}
SCOPES = {'api', 'browser', 'mobile', 'hardware', 'cross-system', 'cli', 'operations', 'data', 'unit', 'build', 'lint', 'static',
          'desktop', 'database', 'service', 'queue', 'embedded', 'game', 'accessibility',
          'performance', 'integration', 'contract', 'pipeline', 'infrastructure', 'ml', 'e2e'}
EXECUTION_STATES = {'queued', 'running', 'completed', 'failed', 'blocked', 'timed_out', 'cancelled'}
KINDS = {'log', 'screenshot', 'video', 'trace', 'har', 'console', 'network', 'json', 'html', 'other'}


def unique_items(items, label):
    if not isinstance(items, list):
        raise ValueError(f'{label} must be a list')
    found = {}
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id'].strip():
            raise ValueError(f'{label} entries need a nonempty string id')
        if item['id'] in found:
            raise ValueError(f'{label}: duplicate id {item["id"]}')
        found[item['id']] = item
    return found


def valid_scope(value):
    return isinstance(value, str) and (value in SCOPES or
        re.fullmatch(r'custom:[a-z0-9][a-z0-9._-]{0,62}', value) is not None)


def has_oracle(value):
    """Reject blank text while preserving existing structured criteria."""
    return bool(value.strip()) if isinstance(value, str) else bool(value)


def validate_record(record):
    if not isinstance(record, dict):
        raise ValueError('record must be an object')
    version = record.get('schema_version')
    if type(version) is not int or version not in (1, 2):
        raise ValueError('unsupported schema_version; supported: 1, 2')
    coverage = record.get('coverage', {})
    if not isinstance(coverage, dict):
        raise ValueError('coverage must be an object')
    for name in ('tested', 'blocked', 'not_reached'):
        values = coverage.get(name, [])
        if not isinstance(values, list) or any(not isinstance(x, str) or not x.strip() for x in values):
            raise ValueError(f'coverage.{name} must contain nonempty strings')
        if len(values) != len(set(values)):
            raise ValueError(f'coverage.{name} contains duplicates')
    groups = [set(coverage.get(k, [])) for k in ('tested', 'blocked', 'not_reached')]
    if any(groups[a] & groups[b] for a,b in ((0,1),(0,2),(1,2))):
        raise ValueError('tested, blocked and not_reached coverage overlap')
    if version == 2:
        for name in ('build', 'environment'):
            if not isinstance(record.get(name), str) or not record[name].strip():
                raise ValueError(f'version 2 requires {name}')
        if 'not_reached' not in coverage:
            raise ValueError('version 2 requires coverage.not_reached')
    if 'inventory' in record:
        for check in unique_items(record['inventory'], 'inventory').values():
            if type(check.get('critical')) is not bool or not valid_scope(check.get('scope')):
                raise ValueError('inventory checks require critical boolean and scope')
    result_items = unique_items(record.get('results', []), 'results')
    for item in result_items.values():
        for field in ('build', 'environment'):
            if field in item and field in record and item[field] != record[field]:
                raise ValueError(f'{item["id"]}: result {field} differs from session')
        if 'provenance' in item and item['provenance'] not in ('observed', 'reported', 'inferred'):
            raise ValueError(f'{item["id"]}: invalid provenance')
        if item.get('outcome') in ('pass', 'fail') and item.get('provenance') == 'inferred':
            raise ValueError('inferred outcome cannot verify a check')
        if item.get('outcome') not in OUTCOMES:
            raise ValueError(f'{item["id"]}: invalid outcome')
        if 'severity' in item and item['severity'] not in ('S1', 'S2', 'S3', 'S4'):
            raise ValueError(f'{item["id"]}: invalid severity')
        if 'layer' in item and item['layer'] not in LAYERS:
            raise ValueError(f'{item["id"]}: invalid layer')
        if item.get('outcome') == 'blocked' and item.get('subtype') not in ('env', 'access', 'data', 'build', 'dependency'):
            raise ValueError(f'{item["id"]}: blocked result requires a subtype')
        evidence = item.get('evidence', [])
        if not isinstance(evidence, list):
            raise ValueError(f'{item["id"]}: evidence must be a list')
        for artifact in evidence:
            if not isinstance(artifact, dict) or artifact.get('kind') not in KINDS:
                raise ValueError(f'{item["id"]}: invalid evidence kind')
            if not isinstance(artifact.get('ref'), str) or not artifact['ref'].strip():
                raise ValueError(f'{item["id"]}: evidence requires a reference')
            if type(artifact.get('redacted')) is not bool:
                raise ValueError(f'{item["id"]}: evidence redacted state must be boolean')
    if 'execution_state' in record and record['execution_state'] not in EXECUTION_STATES:
        raise ValueError('invalid execution_state')
    if 'executions' in record or version == 2:
        executions = unique_items(record.get('executions', []), 'executions')
        for execution in executions.values():
            if execution.get('status') not in EXECUTION_STATES:
                raise ValueError('invalid execution status')
        for item in result_items.values():
            execution_id = item.get('execution_id')
            if execution_id is not None:
                if execution_id not in executions:
                    raise ValueError('result execution_id is not declared')
                if item['outcome'] in ('pass', 'fail') and executions[execution_id]['status'] != 'completed':
                    raise ValueError('pass/fail result links to an incomplete execution')
    if 'inventory' in record:
        inventory = unique_items(record['inventory'], 'inventory')
        if not set(result_items).issubset(inventory):
            raise ValueError('result IDs must be in the declared inventory')
        for item in result_items.values():
            check = inventory[item['id']]
            if 'scope' in item and item['scope'] != check['scope']:
                raise ValueError('result scope differs from inventory')
            if 'critical' in item and (type(item['critical']) is not bool or item['critical'] != check['critical']):
                raise ValueError('result critical status differs from inventory')
            group = 'blocked' if item['outcome'] == 'blocked' else 'tested'
            if item['id'] not in coverage.get(group, []):
                raise ValueError(f'result {item["id"]} must appear in coverage.{group}')
        if set(coverage.get('tested', [])) | set(coverage.get('blocked', [])) != set(result_items):
            raise ValueError('attempted coverage must match result IDs')
        if set(coverage.get('not_reached', [])) != set(inventory) - set(result_items):
            raise ValueError('not_reached coverage must match missing inventory results')
    return record


def load_record(path):
    path = Path(path)
    text = path.read_text(encoding='utf-8')
    if text.lstrip().startswith('{'):
        raw = text
    else:
        lines = text.splitlines()
        if not lines or lines[0] != '---':
            raise ValueError(f'{path}: missing JSON front matter')
        end = next((i for i in range(1, len(lines)) if lines[i] == '---'), None)
        if end is None:
            raise ValueError(f'{path}: missing closing front matter delimiter')
        raw = '\n'.join(lines[1:end])
    try:
        return validate_record(json.loads(raw))
    except (ValueError, TypeError) as error:
        raise ValueError(f'{path}: invalid record: {error}') from error
