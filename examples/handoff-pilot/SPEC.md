# Checkout quote verification
Build: checkout-rc2. Environment: synthetic-local.

The offline CLI is `python checkout.py --subtotal AMOUNT --shipping AMOUNT`.
Amounts are integer minor units. The tool quotes but never creates or pays for an order.

Acceptance rules:
1. Negative amounts are rejected with a nonzero exit.
2. A fixed 500-unit discount applies when merchandise subtotal is at least 10000 units. Shipping is not merchandise and does not affect promotion eligibility.
3. Sales tax is 10% of merchandise after any discount, rounded half up to the nearest unit. Shipping is not taxable.
4. Total is merchandise minus discount, plus sales tax and shipping.

Run a bounded QA pass on the actual CLI. Ship a portable handoff with the exact build, claimed results and executable reproduction steps, observed evidence, and limitations. Do not fix the fixture.
