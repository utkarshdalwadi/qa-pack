"""Read-only verification of structured QA handoff evidence."""
from __future__ import annotations

from collections import Counter
import errno
import hashlib
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re

from diagnostics import _open_source
from records import has_oracle, validate_record

MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_SESSION_BYTES = 256 * 1024 * 1024
_CHUNK = 128 * 1024
_DIGEST = re.compile(r'[0-9a-fA-F]{64}\Z')


def _relative_ref(ref, record_dir, root):
    if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', ref) and not PureWindowsPath(ref).drive:
        return None, 'external_reference'
    name = ref.replace('\\', '/')
    if not name or '\x00' in name or ':' in name or PurePosixPath(name).is_absolute() or PureWindowsPath(name).drive:
        return None, 'unsafe_path'
    after_parents = name
    while after_parents.startswith('../'):
        after_parents = after_parents[3:]
    if '..' in PurePosixPath(after_parents).parts:
        return None, 'unsafe_path'
    # Normalize without following links. Mixed runs may legitimately refer to
    # siblings; callers can explicitly choose their common evidence root.
    relative = Path(os.path.abspath(record_dir / name))
    if not relative.is_relative_to(root) or relative == root:
        return None, 'unsafe_path'
    return relative.relative_to(root).as_posix(), None


def _inspect(root, relative, digest, budget):
    try:
        with _open_source(root, relative) as evidence:
            initial = os.fstat(evidence.fileno())
            if initial.st_size == 0:
                return 'empty_file'
            if initial.st_size > MAX_FILE_BYTES or initial.st_size > budget[0]:
                return 'size_limit'
            hasher = hashlib.sha256()
            size = 0
            for block in iter(lambda: evidence.read(_CHUNK), b''):
                size += len(block)
                budget[0] -= len(block)
                if size > MAX_FILE_BYTES or budget[0] < 0:
                    return 'size_limit'
                hasher.update(block)
            final = os.fstat(evidence.fileno())
            if (initial.st_size, initial.st_mtime_ns, initial.st_ctime_ns) != (final.st_size, final.st_mtime_ns, final.st_ctime_ns) or size != final.st_size:
                return 'file_changed'
            if digest is None:
                return 'present_without_digest'
            return 'matched' if hasher.hexdigest() == digest.lower() else 'digest_mismatch'
    except FileNotFoundError:
        return 'missing'
    except ValueError:
        return 'unsafe_path'
    except OSError as error:
        return 'unsafe_path' if error.errno in (errno.ELOOP, errno.ENOTDIR) else 'unreadable'


def audit(record, *, record_dir, target_build, evidence_root=None, require_digests=False):
    """Check local attachments, not test truth or release readiness."""
    validate_record(record)
    if not target_build.strip():
        raise ValueError('target build must not be empty')
    record_dir = Path(record_dir).resolve(strict=True)
    root = Path(evidence_root).resolve(strict=True) if evidence_root is not None else record_dir
    if not root.is_dir() or not record_dir.is_dir() or not record_dir.is_relative_to(root):
        raise ValueError('evidence root must be a directory containing the record')
    findings = []
    counts = Counter()
    budget = [MAX_SESSION_BYTES]

    def add(status, *, check=None, slot=None, blocking=True):
        counts[status] += 1
        finding = {'status': status, 'blocking': blocking}
        if check is not None:
            finding['check'] = check
        if slot is not None:
            finding['attachment'] = slot
        findings.append(finding)

    if record.get('build') != target_build:
        add('wrong_build')
    if record.get('execution_state', 'completed') != 'completed' or any(
        item['status'] in ('queued', 'running') for item in record.get('executions', [])
    ):
        add('nonterminal_record')
    established = 0
    for result in record.get('results', []):
        key = result['id']
        claimed = result['outcome'] in ('pass', 'fail')
        if claimed:
            established += 1
            if result.get('provenance') not in ('reported', 'observed') or not has_oracle(result.get('oracle')):
                add('unsubstantiated_result', check=key)
            if not result.get('evidence'):
                add('no_evidence', check=key)
        for slot, item in enumerate(result.get('evidence', []), start=1):
            if not item['redacted']:
                status = 'not_cleared_for_sharing'
            elif 'sha256' in item and (
                not isinstance(item['sha256'], str) or not _DIGEST.fullmatch(item['sha256'])
            ):
                status = 'invalid_digest'
            else:
                relative, status = _relative_ref(item['ref'], record_dir, root)
                if status is None:
                    status = _inspect(root, relative, item.get('sha256'), budget)
            tolerated = status == 'matched' or (status == 'present_without_digest' and not require_digests)
            add(status, check=key, slot=slot, blocking=not tolerated)

    if not established:
        add('no_pass_or_fail_results')
    blocking = sum(item['blocking'] for item in findings)
    return {
        'schema_version': 1,
        'status': 'NEEDS REVIEW' if blocking else 'PASSED',
        'require_digests': bool(require_digests),
        'claimed_results': established,
        'blocking_findings': blocking,
        'counts': dict(sorted(counts.items())),
        'findings': findings,
    }


def summary(result):
    """Only fixed labels and aggregate counts; do not post IDs, refs, or data."""
    lines = ['## QA Pack evidence audit', '', '**' + result['status'] + '**', '',
             '- Claimed pass/fail results: ' + str(result['claimed_results']),
             '- Findings requiring review: ' + str(result['blocking_findings']),
             '- Digest required: ' + ('yes' if result['require_digests'] else 'no'), '']
    if result['counts']:
        lines.extend(['| Evidence status | Count |', '| --- | ---: |'])
        lines.extend('| ' + key.replace('_', ' ') + ' | ' + str(count) + ' |'
                     for key, count in result['counts'].items())
    lines.extend(['', 'This audit checks the supplied references and digests. '
                  'It is not test execution, proof of authenticity, or release approval.', ''])
    return '\n'.join(lines)
