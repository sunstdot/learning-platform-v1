import test from 'node:test';
import assert from 'node:assert/strict';
import { consumeSSE } from '../src/utils/sse.js';

test('event names and UTF-8 payloads survive arbitrary network chunk boundaries', async () => {
  const encoded = new TextEncoder().encode('event: status\ndata: "准备课程"\n\nevent: steps\ndata: [{"curriculum_version":2}]\n\n');
  const stream = new ReadableStream({ start(controller) {
    for (let index = 0; index < encoded.length; index += 2) controller.enqueue(encoded.slice(index, index + 2));
    controller.close();
  } });
  const events = [];
  await consumeSSE(stream, (event, data) => events.push([event, data]));
  assert.deepEqual(events, [['status', '准备课程'], ['steps', [{ curriculum_version: 2 }]]]);
});
