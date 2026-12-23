"""Opt-in snapshots of caller-sanitized command reports; never capture stdout.

An explicit ``sanitized: true`` is the caller's attestation, not a redaction or
safety check performed by this module. Diagnostic contents do not determine a
check outcome or extend its declared scope.
"""
from __future__ import annotations

from datetime import datetime, timezone
import errno
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat

MAX_TOTAL_BYTES = 128 * 1024
MAX_ARTIFACTS = 16


def validate_diagnostic_specs(specs):
    """Validate optional ``diagnostic_artifacts`` specs, returning copied specs.

    Each spec is {"path": "reports/assertions.json", "kind": "json" | "log",
    "sanitized": true}. Paths are relative to the project root, not command cwd.
    Invalid configuration raises ValueError before any command should execute.
    """
    if specs is None:
        return []
    if not isinstance(specs, list) or len(specs) > MAX_ARTIFACTS:
        raise ValueError('diagnostic_artifacts must be a list of at most 16 reports')
    result, seen = [], set()
    for spec in specs:
        if not isinstance(spec, dict) or set(spec) != {'path', 'kind', 'sanitized'}:
            raise ValueError('diagnostic report requires only path, kind, and sanitized')
        name = spec['path']
        if not isinstance(name, str) or not name.strip() or len(name) > 2048 or '\x00' in name or '\\' in name or ':' in name:
            raise ValueError('diagnostic path must be a portable project-relative path')
        path = PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or not path.parts:
            raise ValueError('diagnostic path must stay inside the project root')
        name = path.as_posix()
        if name in seen:
            raise ValueError('duplicate diagnostic path')
        if spec['kind'] not in ('json', 'log'):
            raise ValueError('diagnostic kind must be json or log (UTF-8 text)')
        if spec['sanitized'] is not True:
            raise ValueError('diagnostics require explicit caller sanitized: true attestation')
        seen.add(name)
        result.append({'path': name, 'kind': spec['kind'], 'sanitized': True})
    return result


def _epoch(value):
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError as error:
            raise ValueError('started_at must be an epoch or timezone-aware timestamp') from error
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError('started_at timestamp requires a timezone')
        value = value.timestamp()
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError('started_at must be a finite epoch or timezone-aware timestamp')
    return value


def _open_source(root, name):
    """Open a regular file without following symlinks, including parent links."""
    parts = PurePosixPath(name).parts
    if os.name == 'posix' and hasattr(os, 'O_NOFOLLOW'):
        # Traverse with directory descriptors so a concurrent parent rename or
        # symlink replacement cannot redirect the read outside the selected root.
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            for part in parts[:-1]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                os.close(directory)
                directory = child
            descriptor = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        finally:
            os.close(directory)
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            os.close(descriptor)
            raise ValueError('source must be a regular file')
        return os.fdopen(descriptor, 'rb')
    # Platforms without descriptor-relative no-follow opens still reject every
    # symlink/reparse point visible during both path checks and identity checks.
    candidate = root
    for part in parts:
        candidate = candidate / part
        info = candidate.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('source links and reparse points are not allowed')
    if not candidate.resolve().is_relative_to(root) or not stat.S_ISREG(info.st_mode):
        raise ValueError('source must be a regular file inside the project root')
    stream = candidate.open('rb')
    opened = os.fstat(stream.fileno())
    current = candidate.lstat()
    if stat.S_ISLNK(current.st_mode) or (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino) or (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino):
        stream.close()
        raise ValueError('source changed while opening')
    return stream


def _reject_json_constant(value):
    raise ValueError('nonstandard JSON constant')


def collect_diagnostics(specs, *, project_root, output_dir, started_at,
                        evidence_root=None, max_total_bytes=MAX_TOTAL_BYTES):
    """Collect bounded fresh reports and return evidence, diagnostics, total_bytes.

    ``evidence_root`` determines the base for typed evidence refs (default:
    output_dir). Configuration errors raise ValueError. Ordinary missing, stale,
    oversized, invalid, linked, or inaccessible files yield diagnostic status
    entries, with no evidence reference. No partial/truncated reports are saved.
    """
    specs = validate_diagnostic_specs(specs)
    cutoff = _epoch(started_at)
    if type(max_total_bytes) is not int or not 0 < max_total_bytes <= MAX_TOTAL_BYTES:
        raise ValueError('diagnostic total byte limit must be between 1 and 131072')
    root = Path(project_root).resolve()
    if not root.is_dir():
        raise ValueError('diagnostic project root must be an existing directory')
    output = Path(output_dir).resolve()
    base = Path(evidence_root).resolve() if evidence_root is not None else output
    if not output.is_relative_to(base):
        raise ValueError('diagnostic output_dir must be inside evidence_root')
    response = {'evidence': [], 'diagnostics': [], 'total_bytes': 0}
    for spec in specs:
        entry = {'path': spec['path'], 'status': 'unavailable'}
        response['diagnostics'].append(entry)
        try:
            with _open_source(root, spec['path']) as stream:
                before = os.fstat(stream.fileno())
                if before.st_mtime < cutoff:
                    entry.update(status='stale', reason='Report predates this command; it was not copied.')
                    continue
                remaining = max_total_bytes - response['total_bytes']
                if before.st_size > remaining:
                    entry.update(status='oversize', reason='Report exceeds the remaining total byte limit; it was not copied.')
                    continue
                content = stream.read(remaining + 1)
                after = os.fstat(stream.fileno())
                if len(content) > remaining:
                    entry.update(status='oversize', reason='Report exceeds the remaining total byte limit; it was not copied.')
                    continue
                if (before.st_mtime_ns, before.st_size) != (after.st_mtime_ns, after.st_size):
                    entry.update(status='invalid', reason='Report changed during collection; it was not copied.')
                    continue
            try:
                decoded = content.decode('utf-8')
                if spec['kind'] == 'json':
                    json.loads(decoded, parse_constant=_reject_json_constant)
            except (UnicodeError, ValueError, RecursionError):
                entry.update(status='invalid', reason='Report is not valid UTF-8 text or declared JSON; it was not copied.')
                continue
            output.mkdir(parents=True, exist_ok=True)
            suffix = '.json' if spec['kind'] == 'json' else '.log'
            destination = output / (hashlib.sha256(spec['path'].encode('utf-8')).hexdigest()[:20] + suffix)
            created = False
            try:
                with destination.open('xb') as target:
                    created = True
                    target.write(content)
            except OSError:
                if created:
                    destination.unlink(missing_ok=True)
                raise
            ref = destination.relative_to(base).as_posix()
            observed = datetime.now(timezone.utc).isoformat()
            response['evidence'].append({'kind': spec['kind'], 'ref': ref,
                                        'producer': 'qa-pack-diagnostics', 'observed_at': observed,
                                        'redacted': True, 'sanitization': 'caller_attested',
                                        'source_path': spec['path'], 'sha256': hashlib.sha256(content).hexdigest()})
            response['total_bytes'] += len(content)
            entry.update(status='collected', ref=ref, bytes=len(content),
                         reason='Caller attests this report is sanitized; collector does not redact or verify safety. Check outcome and scope are unchanged.')
        except FileNotFoundError:
            entry.update(status='missing', reason='Configured report was not found; no diagnostic evidence was attached.')
        except ValueError:
            entry.update(status='rejected', reason='Source must be a regular local file without links or path escapes.')
        except OSError as error:
            # ELOOP / ENOTDIR are typical no-follow failures for source links.
            status = 'rejected' if error.errno in (errno.ELOOP, errno.ENOTDIR) else 'unavailable'
            entry.update(status=status, reason='Report could not be safely read or its immutable snapshot could not be written (' + type(error).__name__ + ').')
    return response
