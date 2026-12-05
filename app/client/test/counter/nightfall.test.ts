// A command that moves the save to a later day plays one night over the counter, whatever the gap; one that only changes
// the slot plays a brief shift; anything else plays nothing. Read from the day and slot fields, never from text. A tap or
// key goes straight to the end, motion off draws the end at once, and no night runs past its stated length.
import assert from 'node:assert/strict';
import type { Counter } from '../../src/counter/facts';
import { lengthOf, passageOf, type When } from '../../src/counter/room/hour';
import { nightfall } from '../../src/counter/time/nightfall';

const at = (day: number, slot: string, hoursLeft = 6): When => ({
  day: { number: day }, slot: { id: slot, label: slot, closed: false, hoursLeft, sleepBand: 0 },
});
const kind = (a: When | null, b: When): string => passageOf(a, b).kind;

// Which before and after pairs play what.
assert.equal(kind(at(1, 'night'), at(2, 'morning')), 'night', 'the end of a night into the next morning');
assert.equal(kind(at(3, 'night'), at(4, 'morning')), 'night');
for (const gap of [1, 7, 30]) assert.equal(kind(at(5, 'night'), at(5 + gap, 'morning')), 'night', `a gap of ${gap} days is the same night`);
assert.equal(kind(at(2, 'afternoon'), at(9, 'morning')), 'night', 'a skip lands a later day from any slot');
assert.equal(kind(at(2, 'morning'), at(2, 'afternoon')), 'shift');
assert.equal(kind(at(2, 'afternoon'), at(2, 'night')), 'shift');
assert.equal(kind(at(2, 'morning', 6), at(2, 'morning', 3)), 'none', 'hours spent within a slot play nothing');
assert.equal(kind(at(2, 'morning'), at(2, 'morning')), 'none');
assert.equal(kind(null, at(2, 'morning')), 'none', 'nothing drawn before, nothing to fall from');
assert.equal(kind(at(3, 'morning'), at(2, 'morning')), 'none', 'an earlier day is not a night');
assert.ok(passageOf(at(2, 'morning'), at(2, 'afternoon')).depth < passageOf(at(2, 'night'), at(3, 'morning')).depth, 'a shift is lighter than a night');
assert.equal(passageOf(at(2, 'night'), at(3, 'morning')).depth, 1, 'a night goes fully dark, so nothing reads through the swap');

// Lengths: a night is about a second and a half whatever the gap, and none runs past the longest allowed.
assert.ok(Math.abs(lengthOf('night') - 1.5) < 0.01, 'one night, about 1.5 s');
assert.ok(lengthOf('night') <= 3.5 && lengthOf('shift') < lengthOf('night'));

// The passage over a layer, with a hand-made document.
type Fn = (e: unknown) => void;
function stage(motion: string) {
  const heard: Record<string, Fn[]> = {};
  const host = { kids: [] as unknown[], append(k: unknown) { this.kids.push(k); } };
  const layer = { isConnected: true, parentElement: host, append() {}, ownerDocument: undefined as unknown };
  const doc = {
    documentElement: { dataset: { motion } }, body: { append() {} },
    createElement: () => ({ className: '', dataset: {} as Record<string, string>, style: { setProperty() {} }, removed: false, listeners: {} as Record<string, Fn>,
      setAttribute() {}, append() {}, addEventListener(t: string, f: Fn) { this.listeners[t] = f; }, remove() { this.removed = true; } }),
    addEventListener: (t: string, f: Fn) => { (heard[t] ??= []).push(f); },
    removeEventListener: (t: string, f: Fn) => { heard[t] = (heard[t] ?? []).filter((x) => x !== f); },
  };
  layer.ownerDocument = doc;
  return { layer: layer as unknown as HTMLElement, // a fake layer -- node has no DOM
    kids: host.kids as { removed: boolean; listeners: Record<string, Fn> }[], heard };
}
const counter = (day: number, slot: string) => ({ ...at(day, slot), slot: { ...at(day, slot).slot }, day: { number: day, weekday: 'Tuesday', date: '3 February' } }) as unknown as Counter; // only the fields the passage reads -- not a whole counter
const realTimeout = globalThis.setTimeout;
globalThis.setTimeout = (() => 0) as unknown as typeof setTimeout; // the stand-ins never fire -- nothing waits on a real clock here
try {
  let landed = 0;
  const off = stage('off');
  nightfall(off.layer, counter(1, 'night'), counter(2, 'morning'), () => { landed++; });
  assert.equal(landed, 1, 'motion off lands at once');
  assert.equal(off.kids.length, 0, 'and draws no dark');

  const none = stage('on');
  nightfall(none.layer, counter(2, 'morning'), counter(2, 'morning'), () => { landed++; });
  assert.deepEqual([landed, none.kids.length], [2, 0], 'no passage lands at once');

  const run = stage('on');
  nightfall(run.layer, counter(1, 'night'), counter(2, 'morning'), () => { landed++; });
  assert.deepEqual([landed, run.kids.length], [2, 1], 'a night waits for the dark to reach full strength (its fall ending) before it draws the morning');
  const veil = run.kids[0]!;
  veil.listeners['animationend']?.({ animationName: 'veil-in' });
  assert.equal(landed, 3, 'the morning is drawn under the dark');
  assert.equal(run.kids.length, 1, 'which is the same layer, never laid again (that would restart its fade)');
  veil.listeners['animationend']?.({ animationName: 'veil-out' });
  assert.equal(veil.removed, true, 'the dark is removed when it ends');
  assert.equal((run.heard['click'] ?? []).length, 0, 'and listens for nothing more');

  const tapped = stage('on');
  nightfall(tapped.layer, counter(1, 'night'), counter(8, 'morning'), () => { landed++; });
  let stopped = false;
  tapped.heard['click']?.[0]?.({ stopPropagation: () => { stopped = true; }, preventDefault() {} });
  assert.equal(landed, 4, 'a tap goes straight to the morning');
  assert.equal(stopped && tapped.kids[0]?.removed, true, 'the tap is spent on it and the dark is gone');
  tapped.kids[0]?.listeners['animationend']?.({ animationName: 'veil-in' });
  assert.equal(landed, 4, 'the morning is drawn once');
} finally {
  globalThis.setTimeout = realTimeout;
}
