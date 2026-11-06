#!/usr/bin/env python3
"""Compare two QA session Markdown records with JSON front matter."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


# Work both as a standalone installed script and when imported by tests.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from records import load_record, unique_items, validate_record


def _by_id(record: dict) -> dict[str, dict]:
    validate_record(record)
    return unique_items(record.get("results", []), "results")


def _items(values: set[str]) -> str:
    return "\n".join(f"- {value}" for value in sorted(values)) or "- None"


def compare(old: dict, new: dict) -> str:
    old_results, new_results = _by_id(old), _by_id(new)
    old_ids, new_ids = set(old_results), set(new_results)
    changed = []
    comparability = []
    old_inventory = {x['id']: x for x in old.get('inventory', [])}
    new_inventory = {x['id']: x for x in new.get('inventory', [])}
    context_fields = ('oracle', 'scope', 'critical', 'role', 'account', 'data', 'preconditions', 'issue_id', 'provenance')
    def display(value):
        text = json.dumps(value, ensure_ascii=False, sort_keys=True)
        return text if len(text) <= 240 else text[:237] + '...'
    for issue_id in sorted(old_ids & new_ids):
        before = {**old_inventory.get(issue_id, {}), **old_results[issue_id]}
        after = {**new_inventory.get(issue_id, {}), **new_results[issue_id]}
        context = [f'{field}: {display(before.get(field))} → {display(after.get(field))}'
                   for field in context_fields if before.get(field) != after.get(field)]
        producers_before = sorted({e.get('producer', 'unknown') for e in before.get('evidence', [])})
        producers_after = sorted({e.get('producer', 'unknown') for e in after.get('evidence', [])})
        if producers_before != producers_after:
            context.append(f'evidence producers: {display(producers_before)} → {display(producers_after)}')
        if context:
            comparability.append(f'- {issue_id}: ' + '; '.join(context))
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
            f"Build: {old.get('build', 'unknown')} → {new.get('build', 'unknown')}",
            f"Environment: {old.get('environment', 'unknown')} → {new.get('environment', 'unknown')}",
            "Changed setup requires separate interpretation; a diff does not verify a fix.",
            "",
            "## New results",
            _items(new_ids - old_ids),
            "",
            "## Not present in the newer record",
            "Absence is not proof of resolution.",
            _items(old_ids - new_ids),
            "",
            "## Comparability changes",
            "Review changed expectations and conditions before interpreting an outcome change as a verified fix.",
            "\n".join(comparability) or "- None recorded; undeclared context is still unknown.",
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

