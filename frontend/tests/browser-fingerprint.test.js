import test from "node:test";
import assert from "node:assert/strict";
import { webcrypto } from "node:crypto";
import { createBrowserFingerprint } from "../src/utils/browser-fingerprint.js";

test("fingerprint is stable for the same browser attributes", async () => {
  const environment = { navigator: { userAgent: "Browser", language: "zh-CN" },
    screen: { width: 1920, height: 1080 }, crypto: webcrypto, Intl };
  const first = await createBrowserFingerprint(environment);
  assert.match(first, /^[0-9a-f]{64}$/);
  assert.equal(first, await createBrowserFingerprint(environment));
  environment.navigator.language = "en-US";
  assert.notEqual(first, await createBrowserFingerprint(environment));
});

test("fingerprint is optional when Web Crypto is unavailable", async () => {
  assert.equal(await createBrowserFingerprint({}), undefined);
});
