"""Map bounded JUnit, TRX or Flutter test reports onto already declared QA checks."""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree

from result_formats import flutter_cases, trx_cases

MAX_XML_BYTES = 4 * 1024 * 1024
MAX_REPORTS = 16
MAX_MAP_BYTES = 512 * 1024
MAX_CASES = 20000
MAX_MAPPINGS = 1000

_RETRY = {'flakyerror', 'flakyfailure', 'rerunerror', 'rerunfailure', 'retry', 'retried'}
_RETRY_HINTS = _RETRY | {'retries', 'flaky'}
_DETAIL = {'failure', 'error', 'skipped'}
_AUX = {'system-out', 'system-err', 'properties'}
_XML_PROHIBITED = re.compile(r'<!\s*(doctype|entity)\b', re.IGNORECASE)


def _bounded(path, limit, label):
    with Path(path).open('rb') as source:
        content = source.read(limit + 1)
    if len(content) > limit:
        raise ValueError(f'{label} exceeds the supported size limit')
    return content


def _tag(element):
    return element.tag.rsplit('}', 1)[-1].lower()


def _junit_cases(raw, wanted, limit=MAX_CASES):
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError as error:
        raise ValueError('JUnit report must be UTF-8 XML') from error
    if '\x00' in text or _XML_PROHIBITED.search(text):
        raise ValueError('JUnit XML with NUL, DTD or entity declarations is not supported')
    try:
        report = ElementTree.fromstring(text)
    except ElementTree.ParseError as error:
        raise ValueError('JUnit XML could not be parsed') from error
    if _tag(report) not in ('testsuite', 'testsuites'):
        raise ValueError('JUnit XML root must be testsuite or testsuites')
    matched = defaultdict(list)
    count = 0
    # Accept nested suites, but never take a testcase from e.g. a property or
    # some diagnostic subtree merely because it happens to have that tag.
    pending = [report]
    while pending:
        suite = pending.pop()
        for element in suite:
            tag = _tag(element)
            if tag in ('testsuite', 'testsuites'):
                pending.append(element)
            if tag != 'testcase':
                continue
            count += 1
            if count > limit:
                raise ValueError('JUnit report contains too many test cases')
            uid = (element.get('classname', ''), element.get('name'))
            if uid in wanted:
                matched[uid].append(element)
    return matched, count


def _mapping(path, declared):
    raw = _bounded(path, MAX_MAP_BYTES, 'JUnit map')
    try:
        values = json.loads(raw)
    except (ValueError, RecursionError) as error:
        raise ValueError('JUnit map must be a UTF-8 JSON list') from error
    if not isinstance(values, list) or not 0 < len(values) <= MAX_MAPPINGS:
        raise ValueError('JUnit map must contain 1 to 1000 mappings')
    seen_ids, seen_cases, result = set(), set(), []
    for entry in values:
        required = {'id', 'classname', 'name'}
        if not isinstance(entry, dict) or not required <= entry.keys() or entry.keys() - required - {'failure_is_product_assertion'}:
            raise ValueError('Each JUnit mapping requires id, classname and name; failure_is_product_assertion is optional')
        if any(not isinstance(entry[k], str) or len(entry[k]) > 1024 for k in required) or not entry['name'].strip():
            raise ValueError('JUnit mapping requires string identity fields and a nonempty test name')
        key = entry['id']
        if key not in declared or not declared[key]['selected']:
            raise ValueError('JUnit mapping ID must be a selected check in the plan')
        if declared[key]['method'] != 'external':
            raise ValueError('JUnit mapping requires a check with method external')
        failure_policy = entry.get('failure_is_product_assertion', False)
        if type(failure_policy) is not bool:
            raise ValueError('failure_is_product_assertion must be true or false')
        source = (entry['classname'], entry['name'])
        if key in seen_ids or source in seen_cases:
            raise ValueError('JUnit mapping cannot reuse a check ID or testcase identity')
        seen_ids.add(key)
        seen_cases.add(source)
        result.append((key, source, failure_policy))
    return result


def _outcome(matches, product_assertion):
    ambiguous = ('inconclusive', 'retry_or_duplicate',
                 'The report recorded repeated attempts or duplicate identities. Inspect before accepting any pass.')
    if len(matches) != 1:
        return ambiguous
    case = matches[0]
    children = [_tag(e) for e in case]
    # Some exporters put retry or execution hints on the testcase itself.
    # Accept explicit neutral values only. Avoid guessing exporter semantics.
    hints = [(key.rsplit('}', 1)[-1].lower(), value.strip().lower())
             for key, value in case.attrib.items()]
    if (_RETRY.intersection(children)
            or any(value not in ('0', 'false') for key, value in hints if key in _RETRY_HINTS)):
        return ambiguous
    flags = [tag for tag in children if tag in _DETAIL]
    status = (case.get('status') or '').lower()
    attr_flags = {tag for tag in _DETAIL if case.get(tag) is not None}
    if (
        any(value not in ('false', '0') for key, value in hints if key == 'disabled')
        or any(value not in ('true', '1') for key, value in hints if key == 'executed')
        or len(flags) > 1 or attr_flags - set(flags) or set(children) - _DETAIL - _AUX
        or case.get('result') is not None
        or status not in ('', 'run', 'pass', 'passed', 'success', 'skip', 'skipped', 'notrun', 'disabled', 'fail', 'failed', 'error')
    ):
        return 'inconclusive', 'ambiguous_status', 'The reported status is contradictory or not supported.'
    if (status in ('pass', 'passed', 'success') and flags
        or status in ('skip', 'skipped', 'notrun', 'disabled') and set(flags) - {'skipped'}
        or status in ('fail', 'failed') and flags != ['failure']
        or status == 'error' and flags != ['error']):
        return 'inconclusive', 'ambiguous_status', 'The reported status does not agree with the outcome element.'
    if flags == ['skipped'] or status in ('skip', 'skipped', 'notrun', 'disabled'):
        return 'blocked', 'runner_skip', 'The runner explicitly skipped or did not execute this case.'
    if flags == ['error']:
        return 'inconclusive', 'runner_error', 'The runner reported an error; product behavior was not established.'
    if flags == ['failure']:
        if product_assertion:
            return 'fail', 'runner_failure', 'The runner reported failure for a mapped product assertion.'
        return 'inconclusive', 'unclassified_failure', 'The reported failure was not explicitly mapped as a product assertion.'
    return 'pass', 'runner_pass', 'A single mapped result reported a pass without retry markers.'


FORMATS = {
    'junit': (_junit_cases, 'JUnit'),
    'trx': (trx_cases, 'TRX'),
    'flutter': (flutter_cases, 'Flutter JSON'),
}


def prepare_import(plan, *, report_paths, map_path, build, environment, fmt='junit'):
    """Return observations and redacted-scope metadata bytes, without writing files."""
    if fmt not in FORMATS:
        raise ValueError('Report format must be junit, trx or flutter')
    read_cases, label = FORMATS[fmt]
    producer = 'qa-pack-' + fmt
    if build != plan['build'] or environment != plan['environment']:
        raise ValueError(f'{label} source build and environment must match the plan')
    declared = {item['id']: item for item in plan['checks']}
    mapped = _mapping(map_path, declared)
    if not 0 < len(report_paths) <= MAX_REPORTS:
        raise ValueError(f'Provide between 1 and 16 {label} reports')
    seen, input_digests = set(), []
    matches = defaultdict(list)
    count = 0
    wanted = {source for _, source, _ in mapped}
    for report_path in report_paths:
        resolved = Path(report_path).resolve(strict=True)
        if resolved in seen:
            raise ValueError(f'Do not pass the same {label} report path twice')
        seen.add(resolved)
        raw = _bounded(resolved, MAX_XML_BYTES, f'{label} report')
        digest = hashlib.sha256(raw).hexdigest()
        input_digests.append(digest)
        in_report, size = read_cases(raw, wanted, MAX_CASES)
        count += size
        if count > MAX_CASES:
            raise ValueError(f'Combined {label} reports contain too many test cases')
        for uid, cases in in_report.items():
            matches[uid].extend((case, digest) for case in cases)
    observations, snapshots = [], {}
    counts = Counter()
    for key, source, policy in mapped:
        matching = matches.get(source, [])
        if not matching:
            counts['missing'] += 1
            continue
        outcome, code, reason = _outcome([item for item, _ in matching], policy)
        counts[code] += 1
        # The snapshot is a fixed-field extraction rather than a copy of XML.
        # Do not retain test names, logs, messages, properties or stack traces.
        metadata = {'schema_version': 1, 'producer': producer, 'source_digests': sorted({digest for _, digest in matching}),
                    'matching_entries': len(matching), 'classification': code}
        data = (json.dumps(metadata, indent=2, sort_keys=True) + '\n').encode('utf-8')
        ref = f'evidence/{fmt}-' + hashlib.sha256(key.encode('utf-8')).hexdigest() + '.json'
        snapshots[ref] = data
        observation = {
            'id': key, 'outcome': outcome, 'provenance': 'reported', 'build': build,
            'environment': environment, 'reason': reason,
            'evidence': [{'kind': 'json', 'ref': ref, 'producer': producer,
                          'redacted': True, 'sha256': hashlib.sha256(data).hexdigest()}],
        }
        if outcome == 'blocked':
            observation['subtype'] = 'dependency'
        if outcome == 'fail':
            observation['severity'] = declared[key].get('severity_on_fail', 'S2')
        observations.append(observation)
    stats = {'schema_version': 1, 'format': fmt, 'source_digests': input_digests, 'source_cases': count,
             'mapped_checks': len(mapped), 'unmapped_cases': count - sum(map(len, matches.values())),
             'classifications': dict(sorted(counts.items()))}
    return observations, snapshots, stats
