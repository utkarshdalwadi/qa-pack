"""Reproduce the seeded pricing regression and its controls."""
import json
from pathlib import Path
import subprocess
import sys

CLI = Path(__file__).resolve().with_name("checkout.py")


def run(subtotal, shipping):
    return subprocess.run([sys.executable, str(CLI), "--subtotal", str(subtotal),
                           "--shipping", str(shipping)], capture_output=True, text=True)


def value(subtotal, shipping):
    proc = run(subtotal, shipping)
    if proc.returncode:
        raise SystemExit(f"fixture invocation failed: {proc.stderr.strip()}")
    record = json.loads(proc.stdout)
    if record["build"] != "checkout-rc2":
        raise SystemExit("unexpected fixture build")
    return {key: record[key] for key in ("discount", "sales_tax", "total")}


def main():
    checks = [
        (9600, 400, {"discount": 0, "sales_tax": 960, "total": 10960},
         {"discount": 500, "sales_tax": 910, "total": 10410}),
        (10000, 500, {"discount": 500, "sales_tax": 950, "total": 10950}, None),
        (9955, 0, {"discount": 0, "sales_tax": 996, "total": 10951}, None),
    ]
    for subtotal, shipping, expected, retained_fault in checks:
        observed = value(subtotal, shipping)
        if observed != (retained_fault or expected):
            raise SystemExit(f"unexpected fixture result for {subtotal=}, {shipping=}: {observed}")
        print(json.dumps({"subtotal": subtotal, "shipping": shipping, "expected": expected,
                          "observed": observed, "matched": observed == expected}, sort_keys=True))
    invalid = run(-1, 0)
    if invalid.returncode != 2 or invalid.stdout or "nonnegative" not in invalid.stderr:
        raise SystemExit("negative-input control did not behave as specified")
    print("Seeded boundary regression reproduced; qualifying, rounding and rejection controls verified.")
    print("Replay exit 0 attests to the expected benchmark result, not product readiness.")


if __name__ == "__main__":
    main()
