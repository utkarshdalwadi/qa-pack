#!/usr/bin/env python3
"""Compare two QA session Markdown records with JSON front matter."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_record(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError(f"{path}: missing JSON front matter")
    try:
        _, raw, _ = text.split("---", 2)
        record = json.loads(raw)
    except (ValueError, json.JSONDecodeError) as error:
        raise ValueError(f"{path}: invalid JSON front matter: {error}") from error
    if record.get("schema_version") != 1:
        raise ValueError(f"{path}: unsupported schema_version")
    return record


def _by_id(record: dict) -> dict[str, dict]:
    return {item["id"]: item for item in record.get("results", [])}


def _items(values: set[str]) -> str:
    return "\n".join(f"- {value}" for value in sorted(values)) or "- None"


def compare(old: dict, new: dict) -> str:
    old_results, new_results = _by_id(old), _by_id(new)
    old_ids, new_ids = set(old_results), set(new_results)
    changed = []
    for issue_id in sorted(old_ids & new_ids):
        fields = [
            field
            for field in ("outcome", "severity", "layer", "subtype")
            if old_results[issue_id].get(field) != new_results[issue_id].get(field)
        ]
        if fields:
            details = ", ".join(
                f"{field}: {old_results[issue_id].get(field, 'unset')} → "
                f"{new_results[issue_id].get(field, 'unset')}"
                for field in fields
            )
            changed.append(f"- {issue_id}: {details}")

    old_tested = set(old.get("coverage", {}).get("tested", []))
    new_tested = set(new.get("coverage", {}).get("tested", []))
    return "\n".join(
        [
            "# Session diff",
            "",
            "## New results",
            _items(new_ids - old_ids),
            "",
            "## Not present in the newer record",
            "Absence is not proof of resolution.",
            _items(old_ids - new_ids),
            "",
            "## Changed results",
            "\n".join(changed) or "- None",
            "",
            "## Coverage added",
            _items(new_tested - old_tested),
            "",
            "## Coverage no longer tested",
            _items(old_tested - new_tested),
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args()
    try:
        print(compare(load_record(args.old), load_record(args.new)))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
