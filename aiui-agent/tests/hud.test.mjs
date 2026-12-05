// Run: node --test aiui-agent/tests/hud.test.mjs   (no glasses needed)
import test from 'node:test';
import assert from 'node:assert/strict';
import { clean, render, parseModelJson } from '../lib/hud.js';
import { HUD_MAX_CHARS, userText } from '../lib/prompts.js';

test('clips long lines to HUD width', () => {
  const out = clean('NJ Transit Northeast Corridor to Trenton - Track 9');
  assert.ok(out.length <= HUD_MAX_CHARS && out.endsWith('~'));
});

test('swaps unicode arrows and adds hint as third line', () => {
  assert.deepEqual(render({ line1: 'Trenton - Trk 9', line2: '6:42 PM - On time', hint: '← stairs left' }),
    ['Trenton - Trk 9', '6:42 PM - On time', '<- stairs left']);
});

test('parses JSON wrapped in chatter or code fences', () => {
  const r = parseModelJson('Sure!\n```json\n{"status":"answer","line1":"A","line2":"B"}\n```');
  assert.equal(r.line1, 'A'); assert.equal(r.hint, '');
  assert.equal(parseModelJson('no json here'), null);
  assert.equal(parseModelJson('{"foo": 1}'), null);
});

test('user text carries destination and time', () => {
  const t = userText({ mode: 'board', destination: 'Trenton', localTime: 'Fri 6:31 PM' });
  assert.match(t, /Board Lock-On/); assert.match(t, /Trenton/); assert.match(t, /6:31 PM/);
});
