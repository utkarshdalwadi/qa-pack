#!/usr/bin/env python3
"""Preview or install the QA Pack skill files into an existing project."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import stat
import sys

ROOT = Path(__file__).resolve().parent.parent
AGENTS = {'codex': '.agents', 'claude-code': '.claude', 'opencode': '.agents'}
PACKAGES = ('qa-session-lead', 'qa-issue-report', 'qa-release-call')
MAX_FILE = 8 * 1024 * 1024
_SAFE_SEGMENT = re.compile(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]*\Z')


def checked(root, parts):
    """Find a path below a trusted root without accepting links/reparse points."""
    path = root
    for i, part in enumerate(parts):
        path = path / part
        try:
            info = path.lstat()
        except FileNotFoundError:
            return path.joinpath(*parts[i + 1:]), None
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError(f'link or reparse point not allowed: {path}')
        if i < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f'not a directory: {path}')
    return path, info


def contents(path, info):
    if info is None or not stat.S_ISREG(info.st_mode):
        raise ValueError(f'expected regular file: {path}')
    if info.st_size > MAX_FILE:
        raise ValueError(f'file exceeds the installer limit: {path}')
    with path.open('rb') as stream:
        data = stream.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError(f'file exceeds the installer limit: {path}')
    return data


def source_files(repo, names):
    manifest_path, info = checked(repo, ('tools', 'skill-files.json'))
    manifest = json.loads(contents(manifest_path, info))
    if not isinstance(manifest, dict) or set(manifest) != set(PACKAGES):
        raise ValueError('invalid skill file manifest')
    kits = {}
    for name in names:
        raw = manifest[name]
        if not isinstance(raw, list) or any(not isinstance(value, str) for value in raw):
            raise ValueError(f'{name}: invalid file list')
        if 'SKILL.md' not in raw or len(raw) != len({p.casefold() for p in raw}):
            raise ValueError(f'{name}: missing SKILL.md or duplicate paths')
        kit = {}
        for value in raw:
            rel = PurePosixPath(value)
            if rel.is_absolute() or not rel.parts or rel.as_posix() != value or any(
                not _SAFE_SEGMENT.fullmatch(p) or p.endswith('.') for p in rel.parts
            ):
                raise ValueError(f'{name}: invalid manifest path')
            path, info = checked(repo, ('skills', name, *rel.parts))
            kit[rel] = contents(path, info)
        kits[name] = kit
    return kits


def existing_state(project, container, name, files):
    destination, info = checked(project, (*container, name))
    if info is None:
        return 'add', []
    if not stat.S_ISDIR(info.st_mode):
        return 'conflict', [name]
    differences = []
    for relative, expected in files.items():
        path, data = checked(project, (*container, name, *relative.parts))
        if (data is None or not stat.S_ISREG(data.st_mode)
                or data.st_size != len(expected) or contents(path, data) != expected):
            differences.append(relative.as_posix())
    return ('conflict', differences) if differences else ('unchanged', [])


def install(project, agent, names, *, apply=False, repo=ROOT):
    root = Path(project).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('project must be an existing directory')
    if agent not in AGENTS or not names or any(name not in PACKAGES for name in names):
        raise ValueError('select a supported agent and known skills')
    installer_root = Path(repo).resolve(strict=True)
    names = tuple(dict.fromkeys(names))
    kits = source_files(installer_root, names)
    container = (AGENTS[agent], 'skills')
    base, info = checked(root, container)
    if info is not None and not stat.S_ISDIR(info.st_mode):
        raise ValueError(f'not a directory: {base}')
    outcomes = []
    for name, files in kits.items():
        disposition, differences = existing_state(root, container, name, files)
        outcomes.append({'skill': name, 'action': disposition, 'file_count': len(files),
                         'different_paths': differences})
    conflict = any(item['action'] == 'conflict' for item in outcomes)
    if apply and not conflict:
        base.mkdir(parents=True, exist_ok=True)
        for item in outcomes:
            if item['action'] != 'add':
                continue
            name = item['skill']
            try:
                destination, info = checked(root, (*container, name))
                if info is not None:
                    raise FileExistsError(f'skill appeared after preflight: {destination}')
                destination.mkdir()
                for relative, data in kits[name].items():
                    target, info = checked(root, (*container, name, *relative.parts))
                    if info is not None:
                        raise FileExistsError(f'file appeared after preflight: {target}')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open('xb') as stream:
                        stream.write(data)
            except (OSError, ValueError) as error:
                raise ValueError(f'install stopped at {name}; inspect it for partial new files. '
                                 f'Existing files were not overwritten. {error}') from error
            item['action'] = 'installed'
    return {'agent': agent, 'destination': str(base), 'mode': 'apply' if apply else 'preview',
            'preflight_conflict': conflict, 'skills': outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--agent', required=True, choices=AGENTS)
    parser.add_argument('--skill', action='append', choices=PACKAGES, help='Repeat to select skills; defaults to all three.')
    parser.add_argument('--apply', action='store_true', help='Copy new skills only after the preview is reviewed.')
    args = parser.parse_args()
    try:
        result = install(args.project, args.agent, args.skill or PACKAGES, apply=args.apply)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result['preflight_conflict'] else 0


if __name__ == '__main__':
    sys.exit(main())
