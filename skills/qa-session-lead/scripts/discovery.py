"""Path-only discovery. Never load project configuration or execute detected tools."""
import fnmatch
import os
from pathlib import Path
import re
import shutil
from datetime import datetime, timezone

SKIP = set('.git .qa .qa-agent node_modules .venv venv __pycache__ build dist bin obj .dart_tool .gradle target .build Pods .next coverage'.split())
# Manifests are hints, not proof of a particular framework or a working runtime.
STACKS = {
    '.NET': ('*.csproj *.vbproj *.fsproj *.sln *.slnx', 'dotnet vstest.console'),
    'JavaScript / TypeScript': ('package.json deno.json bun.lock', 'node npm pnpm yarn bun deno'),
    'Python': ('pyproject.toml requirements*.txt setup.py Pipfile pytest.ini tox.ini', 'python python3 pytest'),
    'Dart / Flutter': ('pubspec.yaml', 'dart flutter'),
    'Android': ('AndroidManifest.xml gradlew.bat', 'adb emulator gradle'),
    'JVM / Gradle': ('pom.xml build.gradle build.gradle.kts settings.gradle*', 'java mvn gradle'),
    'Apple / Swift': ('Package.swift project.pbxproj Podfile', 'swift xcodebuild xcrun'),
    'Go': ('go.mod go.work', 'go'),
    'Rust': ('Cargo.toml', 'cargo rustc'),
    'C / C++': ('CMakeLists.txt meson.build *.vcxproj', 'cmake ctest gcc clang'),
    'Ruby': ('Gemfile *.gemspec', 'ruby bundle rspec'),
    'PHP': ('composer.json phpunit.xml*', 'php composer phpunit'),
    'Elixir': ('mix.exs', 'mix'),
    'R': ('*.Rproj renv.lock', 'Rscript'),
    'Data': ('dbt_project.yml *.sqlproj', 'dbt sqlite3 psql'),
    'Infrastructure': ('Dockerfile* *compose.y*ml *.tf Chart.yaml', 'docker terraform helm kubectl'),
    'Embedded': ('platformio.ini west.yml *.ino', 'pio west arduino-cli'),
    'Game': ('project.godot *.uproject ProjectVersion.txt', 'godot'),
    'Test automation': ('playwright.config.* cypress.config.* robot.toml', 'robot k6 jmeter appium'),
    'Build automation': ('Makefile Justfile Taskfile.yml', 'make just task'),
}
TEST = re.compile(r'^(?:test[_-]|Test[A-Z])|(?:Tests?|Specs?|IT)\.|[._-](?:test|spec|tests|specs|checks)\.|\.(?:robot|feature|bats|jmx|tftest\.hcl)$')
SPECS = ('openapi', 'swagger', 'acceptance', 'asyncapi', 'device_qa', 'test_plan', 'test-plan')
TOOLS = sorted({tool for _, tools in STACKS.values() for tool in tools.split()})


def inventory(root, test_globs=(), manifest_globs=()):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('project root must exist')
    manifests, specs, tests, detected = [], [], [], set()
    inspected = errors = 0
    truncated = False

    def inaccessible(_):
        nonlocal errors
        errors += 1

    def matches(patterns, rel):
        return any(fnmatch.fnmatchcase(rel, pattern) for pattern in patterns)

    for directory, dirs, files in os.walk(root, followlinks=False, onerror=inaccessible):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not Path(directory, d).is_symlink())
        for name in sorted(files):
            path = Path(directory, name)
            if path.is_symlink():
                continue
            inspected += 1
            if inspected > 20000:
                truncated = True
                break
            rel = path.relative_to(root).as_posix()
            stacks = {key for key, (patterns, _) in STACKS.items() if matches(patterns.split(), name)}
            if name.endswith(('.robot', '.jmx', '.feature')):
                detected.add('Test automation')
            detected.update(stacks)
            if stacks or matches(manifest_globs, rel):
                manifests.append(rel)
            if any(w in name.lower() for w in SPECS) or name.endswith(('.proto', '.graphql', '.feature')):
                specs.append(rel)
            if (TEST.search(name) or name.endswith(('.postman_collection.json', '.cy.ts', '.cy.js'))
                    or '__tests__' in rel.split('/') or matches(test_globs, rel)):
                tests.append(rel)
        if truncated:
            break
    available = [tool for tool in TOOLS if shutil.which(tool)]
    return dict(schema_version=1, root=str(root), discovered_at=datetime.now(timezone.utc).isoformat(),
                manifests=manifests, specification_candidates=specs, test_candidates=tests[:500],
                scan_truncated=truncated, unreadable_directories=errors, test_list_truncated=len(tests)>500,
                available_executables=available,
                tool_hints={key: {tool: tool in available for tool in STACKS[key][1].split()}
                            for key in sorted(detected)},
                note='Paths and PATH lookups only. Inspect commands, devices and criteria before running.')
