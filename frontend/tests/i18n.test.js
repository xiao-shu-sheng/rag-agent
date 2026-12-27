import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

test("shared language resources contain all three translations", async () => {
  const messages = JSON.parse(await readFile(new URL("../../shared/i18n/messages.json", import.meta.url), "utf8"));
  for (const [source, translations] of Object.entries(messages)) {
    assert.ok(source);
    assert.equal(translations.length, 3, source);
    assert.ok(translations.every(value => typeof value === "string" && value.length), source);
  }
  assert.deepEqual(messages["登录"], ["登入", "Sign in", "ログイン"]);
  assert.ok(messages["知识库"]);
});
