// The page's ring reading against the Python rules: readings.json is generated from the rules over every ring of the
// shipped Kit's keeping and the cottage's (with its side effect), and a slice of the six-place sample, closed and open (tests/minigames/ring/test_client_readings.py keeps it true),
// never written by hand.
import assert from 'node:assert/strict';
import type { ThreadingView } from '../../src/api';
import { emptyRing, neighbours, readingOf, withSide, type Act, type Reading, type Ring } from '../../src/threading/reading';
import generated from './fixtures/readings.json';

type Expected = Omit<Reading, 'acts'> & { ring: (string | null)[]; acts: Act[]; side: boolean };
const cases = generated as { table: ThreadingView; readings: Expected[] }[];

let checked = 0;
for (const { table, readings } of cases) {
  for (const { ring, side, ...expected } of readings) {
    const got = readingOf(table, ring);
    assert.deepEqual(got, expected, JSON.stringify(ring));
    assert.equal(withSide(table, got), side, `side ${JSON.stringify(ring)}`);
    checked++;
  }
}
assert.equal(checked, 209 + 501 + 1904 + 1904, 'every shipped ring and the sample slice were compared');

// The control: a mirror that let a feather free what a root holds would not match the generated readings.
const freeBeatsRoot = (acts: Act[]): string => (acts.some((a) => a.kind === 'free') ? 'freed' : acts.some((a) => a.kind === 'hold') ? 'held' : 'unheld');
const stateOf = (r: Expected): string => r.subjects[cases[0]!.table.goal]?.state ?? '';
assert.ok(cases.some(({ readings }) => readings.some((r) => freeBeatsRoot(r.acts) !== stateOf(r))), 'the fixture can tell a wrong rule apart');
const ring: Ring = ['tooth', 'grass', 'feather'];
assert.equal(readingOf(cases[2]!.table, ring).verdict, 'unheld', 'a root keeps a feather from freeing');

// An empty place keeps two charms apart, and an empty ring reads as unheld.
assert.deepEqual(neighbours(['tooth', null, 'bit'], 0), [2]);
assert.deepEqual(neighbours(['tooth', null, null, 'bit'], 0), [3]);
const kit = cases[0]!.table;
assert.deepEqual(emptyRing(kit), [null, null, null, null]);
assert.equal(readingOf(kit, emptyRing(kit)).verdict, 'unheld');

// An open thread has no neighbour beyond its ends; the same ring read closed wraps round.
assert.deepEqual(neighbours(['tooth', 'bit', 'grass'], 0), [2, 1]);
assert.deepEqual(neighbours(['tooth', 'bit', 'grass'], 0, false), [1]);
assert.deepEqual(neighbours(['tooth', 'bit', 'grass'], 2, false), [1]);
