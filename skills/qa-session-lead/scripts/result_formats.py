"""Read .NET TRX and Flutter/Dart JSON test reports as JUnit-style testcases.

Each parser returns the same shape as the JUnit reader: testcases matched to the
wanted (classname, name) identities, and the number of cases read. Results are
turned into small synthetic ``testcase`` elements so that one classifier decides
every outcome, whatever the source format. Nothing from the report's messages,
output or stack traces is kept.
"""
from __future__ import annotations

from collections import defaultdict
import json
import re
from xml.etree import ElementTree

_XML_PROHIBITED = re.compile(r'<!\s*(doctype|entity)\b', re.IGNORECASE)

# TRX outcomes, lowercased. Anything else stays unsupported and is classified
# as ambiguous rather than guessed.
_TRX_OUTCOMES = {
    'passed': None,
    'failed': 'failure',
    'notexecuted': 'skipped',
    'error': 'error',
    'timeout': 'error',
    'aborted': 'error',
}


def _tag(element):
    return element.tag.rsplit('}', 1)[-1]


def _testcase(classname, name, detail=None, status=None):
    case = ElementTree.Element('testcase', {'classname': classname, 'name': name})
    if status is not None:
        case.set('status', status)
    if detail is not None:
        ElementTree.SubElement(case, detail)
    return case


def _collect(cases, wanted, limit):
    matched, count = defaultdict(list), 0
    for case in cases:
        count += 1
        if count > limit:
            raise ValueError('Test report contains too many test cases')
        uid = (case.get('classname', ''), case.get('name'))
        if uid in wanted:
            matched[uid].append(case)
    return matched, count


def _trx_cases(text):
    if '\x00' in text or _XML_PROHIBITED.search(text):
        raise ValueError('TRX with NUL, DTD or entity declarations is not supported')
    try:
        run = ElementTree.fromstring(text)
    except ElementTree.ParseError as error:
        raise ValueError('TRX could not be parsed') from error
    if _tag(run) != 'TestRun':
        raise ValueError('TRX root must be TestRun')
    classes = {}
    for section in run:
        if _tag(section) != 'TestDefinitions':
            continue
        for test in section:
            for method in test:
                if _tag(method) == 'TestMethod':
                    # Older TRX files append ", Assembly, Version=..." to the class.
                    classes[test.get('id')] = (method.get('className') or '').split(',')[0].strip()
    for section in run:
        if _tag(section) != 'Results':
            continue
        for result in section:
            if _tag(result) != 'UnitTestResult':
                continue
            name = result.get('testName')
            if not name:
                raise ValueError('TRX result is missing testName')
            outcome = (result.get('outcome') or '').strip().lower()
            classname = classes.get(result.get('testId'), '')
            if outcome in _TRX_OUTCOMES:
                yield _testcase(classname, name, _TRX_OUTCOMES[outcome])
            else:
                # Inconclusive, Warning, InProgress, Pending and the like.
                yield _testcase(classname, name, status='unsupported')


def _suite_path(path):
    path = (path or '').replace('\\', '/')
    marker = path.rfind('/test/')
    if marker >= 0:
        return path[marker + 1:]
    if path.startswith('test/'):
        return path
    return path.rsplit('/', 1)[-1]


def _dart_cases(text):
    suites, started, done = {}, {}, {}
    order = []
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line.startswith('{'):
            continue  # flutter prints build progress and other plain lines
        try:
            event = json.loads(line)
        except (ValueError, RecursionError) as error:
            raise ValueError(f'Flutter JSON line {number} could not be parsed') from error
        if not isinstance(event, dict):
            continue
        kind = event.get('type')
        if kind == 'suite' and isinstance(event.get('suite'), dict):
            suites[event['suite'].get('id')] = _suite_path(event['suite'].get('path'))
        elif kind == 'testStart' and isinstance(event.get('test'), dict):
            test = event['test']
            if not isinstance(test.get('name'), str):
                raise ValueError('Flutter test event is missing a test name')
            started[test.get('id')] = test
            order.append(test.get('id'))
        elif kind == 'testDone':
            done[event.get('testID')] = event
    for test_id in order:
        test = started[test_id]
        result = done.get(test_id)
        if result is not None and result.get('hidden') is True:
            continue  # loading and teardown placeholders, not user tests
        classname = suites.get(test.get('suiteID'), '')
        name = test['name']
        if result is None:
            yield _testcase(classname, name, status='unsupported')
        elif result.get('skipped') is True:
            yield _testcase(classname, name, 'skipped')
        elif result.get('result') == 'success':
            yield _testcase(classname, name)
        elif result.get('result') == 'failure':
            yield _testcase(classname, name, 'failure')
        elif result.get('result') == 'error':
            yield _testcase(classname, name, 'error')
        else:
            yield _testcase(classname, name, status='unsupported')


def _decode(raw, label):
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError as error:
        raise ValueError(f'{label} report must be UTF-8') from error


def trx_cases(raw, wanted, limit):
    return _collect(_trx_cases(_decode(raw, 'TRX')), wanted, limit)


def flutter_cases(raw, wanted, limit):
    return _collect(_dart_cases(_decode(raw, 'Flutter JSON')), wanted, limit)
