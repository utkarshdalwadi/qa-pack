"""Validate QA profiles and turn them into time-boxed check plans."""
from __future__ import annotations

from pathlib import Path

from common import now
from diagnostics import validate_diagnostic_specs
from records import SCOPES, has_oracle, unique_items, valid_scope


PRESETS = {'smoke', 'change', 'retest', 'acceptance', 'exploratory', 'release'}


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
        if not isinstance(item['title'], str):
            raise ValueError(f'{item["id"]}: title must be a string')
        if not valid_scope(item['scope']):
            raise ValueError(f'{item["id"]}: unknown scope {item["scope"]!r}; use one of '
                             + ', '.join(sorted(SCOPES)) + ', or custom:<name> in lower case')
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
            blocked = item['oracle'].get('blocked_codes', [])
            if (not isinstance(blocked, list) or any(type(x) is not int or x < 0 for x in blocked)
                    or set(blocked).intersection([code, *fails])):
                raise ValueError('blocked_codes must be nonnegative integers distinct from pass and failure codes')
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
