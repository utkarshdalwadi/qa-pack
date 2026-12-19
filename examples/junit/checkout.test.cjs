"use strict";
const assert = require("node:assert/strict");
const { test } = require("node:test");

function calculateOrder(lines, discount = 0) {
  if (!Array.isArray(lines) || lines.length === 0) throw new Error("empty order");
  const subtotal = lines.reduce((sum, row) => sum + row.quantity * row.unitPriceCents, 0);
  return { subtotal, payable: process.env.QA_DEMO_FAULT === "1" ? subtotal : subtotal - discount };
}

test("applies discount to payable total", () => {
  assert.deepEqual(calculateOrder([{ quantity: 2, unitPriceCents: 500 }], 150),
                   { subtotal: 1000, payable: 850 });
});

test("rejects empty order", () => {
  assert.throws(() => calculateOrder([]), /empty order/);
});

test("sends a mobile receipt", { skip: "No device in the synthetic run" }, () => {});
