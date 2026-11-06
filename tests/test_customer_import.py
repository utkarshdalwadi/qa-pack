"""Implementation controls for the deliberately synthetic transfer fixture."""

import csv
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).parents[1] / "examples/customer-import/customer_import.py"
BUILDS = ("RC7", "RC8", "healthy")


class CustomerImportTest(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)

    def csv_file(self, name, rows):
        path = self.root / name
        with path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["name", "email"])
            writer.writerows(rows)
        return path

    def call(self, build, db, command, source, *, dry_run=False, code=0):
        args = [sys.executable, str(SCRIPT), "--build", build, "--db", str(db), command, "--csv", str(source)]
        if dry_run:
            args.append("--dry-run")
        result = subprocess.run(args, text=True, capture_output=True, timeout=5)
        self.assertEqual(code, result.returncode, result.stderr)
        return json.loads(result.stdout if code == 0 else result.stderr)

    def rows(self, db):
        with sqlite3.connect(db) as connection:
            table = connection.execute("SELECT name FROM sqlite_master WHERE name='customers'").fetchone()
            return connection.execute("SELECT name, email FROM customers").fetchall() if table else []

    def test_invalid_later_row_characterizes_atomicity_in_each_snapshot(self):
        seed = self.csv_file("seed.csv", [("Existing", "existing@example.invalid")])
        invalid = self.csv_file("invalid.csv", [("New", "new@example.invalid"), ("Broken", "invalid")])
        for build in BUILDS:
            with self.subTest(build=build):
                db = self.root / f"{build}.sqlite"
                self.call(build, db, "import", seed)
                error = self.call(build, db, "import", invalid, code=2)
                self.assertIn("row 3", error["error"])
                expected = [("Existing", "existing@example.invalid")]
                if build == "RC7":
                    expected.append(("New", "new@example.invalid"))
                self.assertCountEqual(expected, self.rows(db))

    def test_email_case_deduplication_against_existing_and_same_file(self):
        seed = self.csv_file("seed.csv", [("First", "Person@example.invalid")])
        incoming = self.csv_file("incoming.csv", [
            ("Existing variant", "person@EXAMPLE.invalid"),
            ("New first", "new@example.invalid"),
            ("New variant", "NEW@example.invalid"),
            ("Exact duplicate", "new@example.invalid"),
        ])
        for build in BUILDS:
            with self.subTest(build=build):
                db = self.root / f"{build}.sqlite"
                self.call(build, db, "import", seed)
                result = self.call(build, db, "import", incoming)
                expected_added = 1 if build == "healthy" else 3
                self.assertEqual(expected_added, result["rows_added"])
                self.assertEqual(4 - expected_added, result["rows_skipped"])
                self.assertEqual(1 + expected_added, len(self.rows(db)))
                self.assertIn(("First", "Person@example.invalid"), self.rows(db))

    def test_unicode_quoted_names_round_trip_in_all_builds(self):
        customers = [('Zoë "Z" García, Jr.', 'zoe@example.invalid'), ('李明\n第二行', 'li@example.invalid')]
        source = self.csv_file("unicode.csv", customers)
        for build in BUILDS:
            with self.subTest(build=build):
                db = self.root / f"{build}.sqlite"
                exported = self.root / f"{build}.csv"
                self.call(build, db, "import", source)
                self.assertEqual(2, self.call(build, db, "export", exported)["rows_exported"])
                with exported.open(encoding="utf-8", newline="") as stream:
                    reader = csv.reader(stream)
                    self.assertEqual(["name", "email"], next(reader))
                    self.assertCountEqual([list(row) for row in customers], list(reader))
                replay_db = self.root / f"{build}-replay.sqlite"
                self.call(build, replay_db, "import", exported)
                self.assertCountEqual(customers, self.rows(replay_db))

    def test_dry_run_preserves_existing_and_missing_database_on_success_and_failure(self):
        source = self.csv_file("valid.csv", [("Synthetic", "person@example.invalid")])
        invalid = self.csv_file("invalid.csv", [("Would add", "new@example.invalid"), ("Bad", "bad")])
        for build in BUILDS:
            with self.subTest(build=build):
                db = self.root / f"{build}.sqlite"
                result = self.call(build, db, "import", source, dry_run=True)
                self.assertTrue(result["dry_run"])
                self.assertEqual(1, result["rows_added"])
                self.assertFalse(db.exists())
                self.call(build, db, "import", invalid, dry_run=True, code=2)
                self.assertFalse(db.exists())
                self.call(build, db, "import", source)
                before = (db.read_bytes(), db.stat().st_mtime_ns, sorted(p.name for p in self.root.iterdir()))
                self.assertEqual(1, self.call(build, db, "import", source, dry_run=True)["rows_skipped"])
                self.call(build, db, "import", invalid, dry_run=True, code=2)
                after = (db.read_bytes(), db.stat().st_mtime_ns, sorted(p.name for p in self.root.iterdir()))
                self.assertEqual(before, after)

    def test_healthy_contract_validation_and_email_trimming(self):
        good = self.csv_file("good.csv", [("  Renée  ", "  Person@example.invalid  ")])
        db = self.root / "healthy.sqlite"
        self.call("healthy", db, "import", good)
        self.assertEqual([("  Renée  ", "Person@example.invalid")], self.rows(db))
        invalid_rows = [("", "empty@example.invalid"), ("Name", "@example.invalid"),
                        ("Name", "person@"), ("Name", "space @example.invalid")]
        for row in invalid_rows:
            with self.subTest(row=row):
                source = self.csv_file("invalid.csv", [("Pending", "pending@example.invalid"), row])
                self.call("healthy", db, "import", source, code=2)
                self.assertEqual([("  Renée  ", "Person@example.invalid")], self.rows(db))

    def test_build_is_required(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--db", str(self.root / "missing.sqlite"),
                                 "import", "--csv", str(self.root / "missing.csv")],
                                text=True, capture_output=True, timeout=5)
        self.assertEqual(2, result.returncode)
        self.assertIn("--build", result.stderr)
        self.assertEqual([], list(self.root.iterdir()))


if __name__ == "__main__":
    unittest.main()
