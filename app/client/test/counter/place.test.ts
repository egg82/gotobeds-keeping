// Where the player is reading (`talk/place.ts`): writes go one at a time with only the newest waiting, a load waits for
// them, and a place that belongs to another log length is the start of the beat.
import assert from 'node:assert/strict';
import type { CommandResult, PlaceView } from '../../src/api';
import { SHOP_LINES } from '../../src/counter/time/passing';
import { keepPlace, placeAt, placeKept, repliesOf, startPlace } from '../../src/counter/talk/place';
import waitCarter from './fixtures/wait_for_carter_result.json';

const sent: string[] = [];
let release: () => void = () => undefined;
const slow: typeof fetch = async (input, init) => {
  sent.push(`${init?.method} ${String(input)} ${String(init?.body)}`);
  await new Promise<void>((done) => { release = done; });
  return new Response(null, { status: 204 });
};

const at = (index: number): PlaceView => ({ ...startPlace(4), index });
keepPlace(1, at(1), slow);
keepPlace(1, at(2), slow);
keepPlace(1, at(3), slow);
let kept = false;
void placeKept().then(() => { kept = true; });
await Promise.resolve();
assert.deepEqual(sent, ['POST /api/saves/1/place {"after":4,"index":1,"pages":false,"screens":[]}'], 'the first write goes at once');
release();
await new Promise((done) => setTimeout(done, 0));
assert.deepEqual(sent.slice(1), ['POST /api/saves/1/place {"after":4,"index":3,"pages":false,"screens":[]}'], 'then only the newest waiting one');
assert.equal(kept, false, 'a load waits while a write is in flight');
release();
await placeKept();
assert.equal(sent.length, 2);

// Read beside a state: the place for that log length, else the start of the beat (a command landed between the reads,
// or the place could not be read).
const carter = (waitCarter as CommandResult).place;
assert.equal(placeAt(carter.after, { ok: true, value: carter }), carter);
assert.deepEqual(placeAt(carter.after + 1, { ok: true, value: carter }), startPlace(carter.after + 1));
assert.deepEqual(placeAt(3, { ok: false, status: 503 }), startPlace(3));

// Days passed: every line the command said is a reply, in order; the shop's line for the days follows them unless the
// command brought a shop line of its own (a chapter skip's), which stands in its place.
const shop = { id: 's', speaker: { kind: 'shop' as const, id: null, name: null }, mood: 'calm', spans: [], figures: [] };
const villager = { ...shop, id: 'v', speaker: { kind: 'villager' as const, id: 'hob', name: 'Hob' } };
const days = (n: number) => carter.passed.slice(0, 1).flatMap(() => Array.from({ length: n }, () => carter.passed[0]!));
const waited = { ...carter, said: [{ line: villager, people: [] }], passed: days(1) };
assert.deepEqual(repliesOf(waited).map((r) => r.line.id), ['v', 'days_passed']);
assert.equal(repliesOf(waited).at(-1)?.line.spans[0]?.text, SHOP_LINES.one);
for (const n of [2, 7, 30]) {
  assert.equal(repliesOf({ ...waited, passed: days(n) }).at(-1)?.line.spans[0]?.text, SHOP_LINES.several, `${n} days read the same line`);
}
const skipped = { ...waited, said: [{ line: shop, people: [] }, { line: villager, people: [] }], passed: days(7) };
assert.deepEqual(repliesOf(skipped).map((r) => r.line.id), ['s', 'v'], 'the content\'s own shop line stands in for the count\'s');
assert.deepEqual(repliesOf({ ...waited, passed: [] }).map((r) => r.line.id), ['v'], 'no days passed, no line for them');
assert.ok(carter.pages && carter.passed.length > 0, 'a captured wait opens its pages');
