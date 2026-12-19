"""Exercise QA Pack with real Node test-runner XML from a synthetic fixture."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1] / 'skills/qa-session-lead/scripts/qa.py'
CASES = (
    ('PRICE-DISCOUNT', 'applies discount to payable total', 'unit'),
    ('ORDER-EMPTY', 'rejects empty order', 'unit'),
    ('MOBILE-RECEIPT', 'sends a mobile receipt', 'mobile'),
    ('BROWSER-CHECKOUT', 'browser completes checkout', 'browser'),
)


def call(*args, env=None, stdout=None, expected=0):
    done = subprocess.run(args, env=env, stdout=stdout, check=False)
    if done.returncode != expected:
        raise SystemExit(f'{Path(args[0]).name} returned {done.returncode}; expected {expected}')


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def run_demo(directory, scenario, *, expected_assertion_failure, node):
    directory.mkdir()
    build = f'checkout-fixture-{scenario}'
    environment = 'synthetic-local'
    report = directory / 'node-junit.xml'
    profile = directory / 'profile.json'
    plan = directory / 'plan.json'
    mapping = directory / 'mapping.json'
    handoff = directory / 'handoff'
    command = [sys.executable, str(CLI)]
    with report.open('wb') as raw:
        call(node, '--test', '--test-reporter', 'junit', str(HERE / 'checkout.test.cjs'),
             env={**os.environ, 'QA_DEMO_FAULT': '1' if expected_assertion_failure else '0'},
             stdout=raw, expected=1 if expected_assertion_failure else 0)
    write(profile, {
        'schema_version': 1, 'project': 'Checkout example', 'build': build,
        'environment': environment, 'root': str(HERE),
        'checks': [
            {'id': key, 'title': name, 'scope': scope, 'critical': True, 'method': 'external',
             'oracle': 'The mapped runner verifies the named synthetic check.', 'tags': ['release']}
            for key, name, scope in CASES
        ],
    })
    write(mapping, [
        {'id': key, 'classname': 'test', 'name': name, 'failure_is_product_assertion': key == 'PRICE-DISCOUNT'}
        for key, name, _ in CASES
    ])
    call(*command, 'plan', '--profile', str(profile), '--preset', 'release', '--out', str(plan))
    call(*command, 'import-junit', '--plan', str(plan), '--mapping', str(mapping),
         '--report', str(report), '--source-build', build, '--source-environment', environment,
         '--out', str(handoff))
    session_file = handoff / 'session.json'
    call(*command, 'audit-evidence', str(session_file), '--target-build', build, '--require-digests',
         '--out', str(directory / 'audit.json'))
    call(*command, 'report', str(session_file), '--target-build', build, '--out', str(directory / 'review.md'))
    record = json.loads(session_file.read_text(encoding='utf-8'))
    actual = {entry['id']: entry['outcome'] for entry in record['results']}
    expected = {'PRICE-DISCOUNT': 'fail' if expected_assertion_failure else 'pass',
                'ORDER-EMPTY': 'pass', 'MOBILE-RECEIPT': 'blocked'}
    if actual != expected or record['coverage']['not_reached'] != ['BROWSER-CHECKOUT']:
        raise SystemExit(f'unexpected fixture results: {actual}')
    if '**HOLD**' not in (directory / 'review.md').read_text(encoding='utf-8'):
        raise SystemExit('fixture must not clear the release gate with a blocked mobile and missing browser check')
    return {'build': build, 'results': actual, 'not_reached': record['coverage']['not_reached'],
            'evidence_audit': 'PASSED', 'declared_gate': 'HOLD'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    node = shutil.which('node')
    if node is None:
        parser.error('Node.js with the built-in JUnit reporter is required for this optional demo')
    args.out.mkdir(parents=True, exist_ok=False)
    result = [
        run_demo(args.out / 'healthy', 'healthy', expected_assertion_failure=False, node=node),
        run_demo(args.out / 'fault', 'fault', expected_assertion_failure=True, node=node),
    ]
    write(args.out / 'demo-summary.json', result)
    print('Demo verified: both evidence audits pass; both declared release gates HOLD. See demo-summary.json.')


if __name__ == '__main__':
    main()
