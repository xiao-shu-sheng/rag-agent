import test from "node:test";
import assert from "node:assert/strict";
import { readEventStream } from "../src/utils/event-stream.js";

test("reads events across chunk and UTF-8 boundaries", async () => {
  const bytes = new TextEncoder().encode('event: delta\ndata: {"text":"你好"}\n\nevent: done\ndata: {}\n\n');
  const stream = new ReadableStream({
    start(controller) {
      for (const byte of bytes) controller.enqueue(Uint8Array.of(byte));
      controller.close();
    },
  });
  const events = [];
  await readEventStream(stream, (type, data) => events.push([type, data]));
  assert.deepEqual(events, [["delta", { text: "你好" }], ["done", {}]]);
});
