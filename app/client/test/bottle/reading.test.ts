// The page's bottle reading against the Python rules: readings.json is generated from the rules over every stack of
// distinct items up to each bottle's layers, for the tests' First and Lettice's bottle and the shipped First
// (tests/minigames/bottle/test_client_readings.py keeps it true), never written by hand.
import assert from 'node:assert/strict';
import type { BottleView } from '../../src/api';
import { readingOf, type Reading } from '../../src/bottle/reading';
import generated from './fixtures/readings.json';

type Expected = Reading & { plan: string[] };
const cases = generated as { table: BottleView; readings: Expected[] }[];

let checked = 0;
for (const { table, readings } of cases) {
  for (const { plan, ...expected } of readings) {
    assert.deepEqual(readingOf(table, plan), expected, `${table.id} ${JSON.stringify(plan)}`);
    checked++;
  }
}
assert.equal(checked, 10 + 1237 + 10, 'every stack of the three bottles was compared');

// The control: a mirror that let sundew reach a call beneath it, not above, would not match.
const lettice = cases.find(({ table }) => table.id === 'lettice');
assert.ok(lettice !== undefined);
assert.deepEqual(readingOf(lettice.table, ['sundew', 'water']).comes, ['drowned'], 'sundew beneath lets the call reach the fen');
assert.deepEqual(readingOf(lettice.table, ['water', 'sundew']).comes, [], 'sundew over a call does nothing');
assert.equal(readingOf(lettice.table, ['sundew', 'water', 'braid', 'mirror', 'honey']).status, 'answered');
