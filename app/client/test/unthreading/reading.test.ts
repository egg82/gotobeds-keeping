// The page's releasing reading against the Python rules: readings.json is generated from the rules over every plan of up
// to three charms of the mock-up's First, practice ring and Maud's keeping, and that keeping let out by an earlier releasing
// (tests/minigames/unthread/test_client_readings.py keeps it true), never written by hand.
import assert from 'node:assert/strict';
import type { UnthreadingView } from '../../src/api';
import { readingOf, type Reading } from '../../src/unthreading/reading';
import generated from './fixtures/readings.json';

type Expected = Reading & { plan: string[] };
const cases = generated as { table: UnthreadingView; readings: Expected[] }[];

let checked = 0;
for (const { table, readings } of cases) {
  for (const { plan, ...expected } of readings) {
    assert.deepEqual(readingOf(table, plan), expected, `${table.id} ${JSON.stringify(plan)}`);
    checked++;
  }
}
assert.equal(checked, 86 + 86 + 586 + 401 + 260 + 260, 'every plan of the six rings was compared');

// The control: a mirror that numbered places on the closed-up cord, not the whole one, would not match.
assert.ok(cases.some(({ readings }) => readings.some((r) => r.plan.length > 0 && r.quiet.some((q) => q >= r.left.length))),
  'the fixture can tell compact numbering apart');
const [first] = cases;
assert.ok(first !== undefined);
assert.equal(readingOf(first.table, ['lead']).status, 'released', "the First's lead off frees the supper");
assert.equal(readingOf(first.table, ['thread']).fates['supper'], 'lost', 'its own name off loses it for good');
const letOut = cases.find(({ table }) => table.settled.length > 0);
assert.ok(letOut !== undefined, 'the fixture has a keeping let out by an earlier releasing');
assert.equal(readingOf(letOut.table, []).fates['wed'], 'freed', 'a settled subject starts freed');
assert.equal(readingOf({ ...letOut.table, settled: [] }, []).fates['wed'], undefined,
  'the control: without settled the same cord holds it');

// A ring released a visit at a time: another visit's charms keep their neighbours apart and do nothing, and a subject
// an earlier releasing freed takes its charms off the cord.
const two = cases.find(({ table }) => table.inert.length > 0);
assert.ok(two !== undefined, 'the fixture has a releasing with inert charms');
assert.equal(readingOf(two.table, []).status, 'open', "b's free is inert, so a is not freed at the start");
assert.equal(readingOf({ ...two.table, inert: [] }, []).fates['b'], 'freed', 'the control: live, the same cord frees b at once');
const second = cases.find(({ table }) => table.gone.length > 0 && table.settled.length > 0);
assert.ok(second !== undefined, 'the fixture has a freed subject whose charms are gone');
assert.ok(!readingOf(second.table, []).left.some((i) => second.table.gone.includes(second.table.charms[i]?.id ?? '')));
