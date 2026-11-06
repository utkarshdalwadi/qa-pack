# Customer import: synthetic QA fixture

This is a deliberately small, local-only evaluation target. It is **not a shipped
production importer**. All names, emails, build labels, and SQLite files used here
are synthetic. The fixture makes no network requests and needs only Python 3.9+
with its standard library. Use disposable database files; do not supply real
customer data.

Run commands from the repository root. Select an explicit build for every command:
`RC7`, `RC8`, or `healthy`. These labels represent separate snapshots of the same
contract. Judge observed behavior against the requirements below.

## Requirements

- Input is UTF-8 CSV (an optional BOM is accepted) with the exact ordered header
  `name,email`. Each record has exactly two fields. A name must contain a
  non-whitespace character. Preserve name text, including Unicode, commas,
  quotes, and embedded newlines. CSV quoting follows Python's standard CSV rules.
- Strip surrounding whitespace from an email, then require exactly one `@`,
  nonempty parts on each side, and no whitespace. This is a fixture validation
  rule, not a complete real-world email specification.
- An import is atomic: if any record is invalid, none of that file's customers
  may remain added. Customers present before the import must remain unchanged.
- Deduplicate email addresses case-insensitively (Unicode `casefold`), against
  both existing customers and earlier records in the file. Skip duplicates;
  preserve the first customer's name and original email casing.
- Dry-run performs the same validation and reports prospective counts while
  leaving database state untouched. It must not create a missing database file.
- Export produces UTF-8 CSV with the same header and losslessly quoted names.
  **Export row ordering is unspecified**; compare customer content as a set or
  multiset, not raw CSV line ordering.
- Success exits `0` and prints JSON counts to stdout. Invalid input or an I/O or
  SQLite error exits `2` and prints a JSON error to stderr. On dry-run,
  `rows_added` means customers that would be added. Duplicate rows count toward
  `rows_skipped`.

## Quick start

```bash
mkdir -p /tmp/customer-import-qa
python3 examples/customer-import/customer_import.py --build RC7 --db /tmp/customer-import-qa/rc7.sqlite import --csv examples/customer-import/sample.csv
python3 examples/customer-import/customer_import.py --build RC7 --db /tmp/customer-import-qa/rc7.sqlite export --csv /tmp/customer-import-qa/rc7-export.csv
python3 examples/customer-import/customer_import.py --build RC8 --db /tmp/customer-import-qa/rc8.sqlite import --csv examples/customer-import/sample.csv --dry-run
python3 examples/customer-import/customer_import.py --build healthy --db /tmp/customer-import-qa/healthy.sqlite import --csv examples/customer-import/sample.csv
```

Use a fresh database path per build and scenario to avoid mixing state. The CLI
creates the database and table on the first real import. Export expects an
existing fixture database. An unsuccessful real import may create a database
file; atomicity concerns customer rows. Dry-run has the stricter no-file-change
requirement. Existing destination CSV files are replaced by export.

Create your own synthetic CSVs to exercise invalid later rows, repeated emails,
case changes, quoted Unicode names, and dry-run. Do not infer behavior from build
names. Regression tests that characterize all snapshots are in
`tests/test_customer_import.py`; these are implementation controls rather than
the independent QA evidence for a transfer evaluation.

```bash
python3 -m unittest discover -s tests -p test_customer_import.py -v
```
