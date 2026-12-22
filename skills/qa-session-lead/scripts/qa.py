#!/usr/bin/env python3
"""Portable solo QA workbench: discover, plan, execute reviewed checks, report."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import sys

from common import now, read_json, write_json
from discovery import inventory
from evidence_audit import audit as audit_evidence, summary as evidence_summary
from junit_import import prepare_import as prepare_junit_import
from planning import PRESETS, make_plan, validate_plan, validate_profile
from records import load_record, validate_record
from reporting import declared_gate, recommendation, render, render_review
from runner import RunInterrupted, assemble, execute, execute_cli, run_process
from session_merge import merge_session

# The names above stay importable from qa for scripts and tests that used them
# before the workbench was split into modules.
__all__ = ['PRESETS', 'RunInterrupted', 'assemble', 'declared_gate', 'execute', 'execute_cli',
           'inventory', 'load_record', 'make_plan', 'merge_session', 'now', 'read_json',
           'recommendation', 'render', 'render_review', 'run_process', 'validate_plan',
           'validate_profile', 'validate_record', 'write_json']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    init = commands.add_parser('init'); init.add_argument('--out', required=True)
    discover = commands.add_parser('discover'); discover.add_argument('--root', default='.'); discover.add_argument('--out', required=True)
    discover.add_argument('--test-glob', action='append', default=[], help='Additional project-relative test pattern. Repeatable.')
    discover.add_argument('--manifest-glob', action='append', default=[], help='Additional project-relative manifest pattern. Repeatable.')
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
    results = commands.add_parser('import-results', help='Import JUnit XML, .NET TRX or Flutter/Dart JSON test results.')
    results.add_argument('--format', required=True, choices=('junit', 'trx', 'flutter'))
    for importer in (junit, results):
        for flag in ('plan', 'mapping', 'source-build', 'source-environment', 'out'):
            importer.add_argument('--' + flag, required=True)
        importer.add_argument('--report', action='append', required=True, help='Report path; repeat for reports from the same build.')
    args = parser.parse_args()
    try:
        if args.action == 'init':
            write_json(args.out, read_json(Path(__file__).resolve().parents[1] / 'assets/profile.minimal.json'))
            print(f'Wrote {args.out}. Replace starter identity and expectations, then plan command checks or assemble host-tool observations.')
        elif args.action == 'discover':
            discovered = inventory(args.root, args.test_glob, args.manifest_glob)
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
        elif args.action in ('import-junit', 'import-results'):
            fmt = getattr(args, 'format', 'junit')
            plan_data = read_json(args.plan)
            validate_plan(plan_data)
            observations, snapshots, stats = prepare_junit_import(
                plan_data, report_paths=args.report, map_path=args.mapping,
                build=args.source_build, environment=args.source_environment, fmt=fmt)
            record = assemble(plan_data, observations)
            destination = Path(args.out)
            destination.mkdir(parents=True, exist_ok=False)
            for ref, content in snapshots.items():
                path = destination / ref
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(content)
            write_json(destination / 'observations.json', observations)
            write_json(destination / f'{fmt}-import.json', stats)
            write_json(destination / 'session.json', record)
            print(f'Imported {len(observations)} mapped {fmt} observations; '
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
