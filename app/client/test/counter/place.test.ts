// Where the player is reading (`talk/place.ts`): writes go one at a time with only the newest waiting, a load waits for
// them, and a place that belongs to another log length is the start of the beat.
import assert from 'node:assert/strict';
import type { CommandResult, PlaceView } from '../../src/api';
import { keepPlace, passingOf, placeAt, placeKept, repliesOf, startPlace } from '../../src/counter/talk/place';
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

// Days passed: the shop's own lines go on the pages, a villager's stays a reply.
const shop = { id: 's', speaker: { kind: 'shop' as const, id: null, name: null }, mood: 'calm', spans: [], figures: [] };
const villager = { ...shop, id: 'v', speaker: { kind: 'villager' as const, id: 'hob', name: 'Hob' } };
const said = [{ line: shop, people: [] }, { line: villager, people: [] }];
const waited = { ...carter, said };
assert.deepEqual(passingOf(waited).map((l) => l.id), ['s']);
assert.deepEqual(repliesOf(waited).map((r) => r.line.id), ['v']);
assert.deepEqual(repliesOf({ ...waited, passed: [] }).map((r) => r.line.id), ['s', 'v'], 'with no days passed, both are replies');
assert.ok(carter.pages && carter.passed.length > 0, 'a captured wait opens its pages');
