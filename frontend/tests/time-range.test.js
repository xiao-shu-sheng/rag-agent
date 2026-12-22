import test from "node:test";
import assert from "node:assert/strict";
import { timeRange } from "../src/utils/time-range.js";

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
