import test from "node:test";
import assert from "node:assert/strict";
import { timeRange, datesToRange, rangeToDates } from "../src/utils/time-range.js";

test("presets use local calendar boundaries", () => {
  const now = new Date(2026, 5, 15, 12);
  const today = timeRange("today", now);
  const week = timeRange("week", now);
  const month = timeRange("month", now);
  const half = timeRange("half", now);
  assert.equal(new Date(today.start).getDate(), 15);
  assert.equal(new Date(today.end).getDate(), 16);
  assert.equal(new Date(week.start).getDate(), 9);
  assert.equal(new Date(month.start).getDate(), 1);
  assert.equal(new Date(half.start).getMonth(), 0);
  assert.equal(half.end, today.end);
});

test("datetime picker preserves ISO boundaries and rejects incomplete ranges", () => {
  const range = timeRange("week", new Date(2026, 5, 15, 12));
  assert.deepEqual(datesToRange(rangeToDates(range)), range);
  assert.equal(datesToRange(null), null);
  assert.equal(datesToRange([new Date(2), new Date(1)]), null);
  assert.equal(rangeToDates({ start: "invalid", end: "invalid" }), null);
});
