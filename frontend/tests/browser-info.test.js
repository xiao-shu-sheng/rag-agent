import test from "node:test";
import assert from "node:assert/strict";
import { getBrowserInfo } from "../src/utils/browser-info.js";

test("classifies operating system and device", () => {
  const cases = [
    ["Windows NT 10.0", "Windows", "desktop"],
    ["Macintosh; Intel Mac OS X", "macOS", "desktop"],
    ["Linux; Android 14; Mobile", "Android", "mobile"],
    ["Linux; Android 14; Tablet", "Android", "tablet"],
    ["iPhone; CPU iPhone OS", "iOS", "mobile"],
    ["Linux x86_64", "Linux", "desktop"],
    ["", "Unknown", "Unknown"],
  ];
  for (const [userAgent, os, device] of cases) {
    assert.deepEqual(getBrowserInfo({ userAgent }), { os, device });
  }
  assert.deepEqual(getBrowserInfo({ userAgent: "Macintosh", maxTouchPoints: 5 }),
    { os: "iOS", device: "tablet" });
});
