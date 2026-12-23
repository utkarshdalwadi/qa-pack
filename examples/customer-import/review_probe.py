#!/usr/bin/env python3
"""Reproduce CSV import atomicity and a passing control on a disposable database."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def probe(build, case):
    script = Path(__file__).with_name('customer_import.py')
    with TemporaryDirectory(prefix='qa-import-review-') as work:
        root = Path(work)
        prefix = [sys.executable, str(script), '--build', build,
                  '--db', str(root / 'scratch.sqlite')]

        def import_rows(name, rows):
            path = root / name
            with path.open('w', encoding='utf-8', newline='') as out:
                csv.writer(out).writerows([('name', 'email'), *rows])
            return subprocess.run([*prefix, 'import', '--csv', str(path)],
                                  capture_output=True, text=True, timeout=5)

        existing = ('Existing', 'existing@example.invalid')
        new = ('New', 'new@example.invalid')
        if import_rows('seed.csv', [existing]).returncode != 0:
            raise RuntimeError('could not seed the disposable database')
        rows = [new, ('Bad', 'invalid')] if case == 'atomicity' else [new]
        checked = import_rows('check.csv', rows)
        export = root / 'export.csv'
        subprocess.run([*prefix, 'export', '--csv', str(export)], check=True,
                       capture_output=True, timeout=5)
        with export.open(encoding='utf-8', newline='') as stream:
            reader = csv.reader(stream)
            if next(reader, None) != ['name', 'email']:
                raise RuntimeError('export did not have the expected header')
            actual_rows = sorted(reader)
        expected_rows = [existing] if case == 'atomicity' else sorted([existing, new])
        return {'build': build, 'case': case,
                'expected': {'exit_code': 2 if case == 'atomicity' else 0,
                             'exported_rows': [list(row) for row in expected_rows]},
                'actual': {'exit_code': checked.returncode, 'exported_rows': actual_rows}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', required=True, choices=('RC7', 'RC8', 'healthy'))
    parser.add_argument('--case', required=True, choices=('atomicity', 'valid-control'))
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    try:
        detail = probe(args.build, args.case)
        data = json.dumps(detail, indent=2) + '\n'
        if args.report:
            # The caller must choose a unique path for a new observation.
            with args.report.open('x', encoding='utf-8') as stream:
                stream.write(data)
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'Could not complete probe ({type(error).__name__}).', file=sys.stderr)
        return 2
    print(data, end='')
    return int(detail['expected'] != detail['actual'])


if __name__ == '__main__':
    sys.exit(main())
