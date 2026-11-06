#!/usr/bin/env python3
"""Synthetic, local-only importer used as a transferable QA target."""

import argparse
import csv
import json
from pathlib import Path
import sqlite3
import sys


BUILDS = ("RC7", "RC8", "healthy")
SCHEMA = "CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL)"


class ImportProblem(ValueError):
    pass


def email_key(email, build):
    return email.casefold() if build == "healthy" else email


def read_rows(path):
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames != ["name", "email"]:
            raise ImportProblem("CSV header must be exactly: name,email")
        for number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ImportProblem(f"row {number}: expected exactly two fields")
            name, email = row["name"], row["email"].strip()
            if not name.strip():
                raise ImportProblem(f"row {number}: name is required")
            if email.count("@") != 1 or any(char.isspace() for char in email):
                raise ImportProblem(f"row {number}: email must have one @ and no whitespace")
            if not all(email.split("@")):
                raise ImportProblem(f"row {number}: email must have nonempty local and domain parts")
            yield name, email


def existing_emails(db):
    if not db.exists():
        return []
    with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        return [row[0] for row in connection.execute("SELECT email FROM customers")]


def import_customers(db, source, build, dry_run):
    connection = None
    added = skipped = 0
    try:
        if dry_run:
            known = {email_key(email, build) for email in existing_emails(db)}
        else:
            connection = sqlite3.connect(db)
            connection.execute("BEGIN")
            connection.execute(SCHEMA)
            known = {email_key(row[0], build) for row in connection.execute("SELECT email FROM customers")}
        for name, email in read_rows(source):
            key = email_key(email, build)
            if key in known:
                skipped += 1
                continue
            if connection is not None:
                connection.execute("INSERT INTO customers (name, email) VALUES (?, ?)", (name, email))
                if build == "RC7":
                    connection.commit()
            known.add(key)
            added += 1
        if connection is not None:
            connection.commit()
    except Exception:
        if connection is not None:
            connection.rollback()
        raise
    finally:
        if connection is not None:
            connection.close()
    return {"build": build, "dry_run": dry_run, "rows_added": added, "rows_skipped": skipped}


def export_customers(db, destination, build):
    if db.resolve() == destination.resolve():
        raise ImportProblem("CSV destination must differ from the SQLite database")
    with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        rows = connection.execute("SELECT name, email FROM customers").fetchall()
    with destination.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["name", "email"])
        writer.writerows(rows)
    return {"build": build, "rows_exported": len(rows)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", choices=BUILDS, required=True)
    parser.add_argument("--db", type=Path, required=True, help="path to a disposable synthetic SQLite file")
    commands = parser.add_subparsers(dest="command", required=True)
    importer = commands.add_parser("import")
    importer.add_argument("--csv", type=Path, required=True)
    importer.add_argument("--dry-run", action="store_true")
    exporter = commands.add_parser("export")
    exporter.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "import":
            result = import_customers(args.db, args.csv, args.build, args.dry_run)
        else:
            result = export_customers(args.db, args.csv, args.build)
    except (ImportProblem, csv.Error, OSError, sqlite3.Error, UnicodeError) as error:
        print(json.dumps({"build": args.build, "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
