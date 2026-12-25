import test from 'node:test';
import assert from 'node:assert/strict';
import { createEventParser } from '../src/stream-parser.js';

test('parses events split across network chunks', () => {
  const events = [];
  const parse = createEventParser((event, data) => events.push([event, data]));
  parse('event: delta\ndata: {"te');
  parse('xt":"你好"}\n');
  parse('\nevent: done\ndata: {"answer":"你好"}\n\n');
  assert.deepEqual(events, [['delta',{text:'你好'}], ['done',{answer:'你好'}]]);
});
