// The page's forgetting reading against the Python rules: readings.json is generated from the rules over every plan of
// the prototype's First and seven-herb bundle, the shipped First and the two shipped smokes (tests/minigames/forget/test_client_readings.py
// keeps it true), never written by hand.
import assert from 'node:assert/strict';
import type { ForgettingView } from '../../src/api';
import { readingOf, type Plan, type Reading } from '../../src/forgetting/reading';
import generated from './fixtures/readings.json';

type Expected = Reading & { plan: Plan };
const cases = generated as { table: ForgettingView; readings: Expected[] }[];

let checked = 0;
for (const { table, readings } of cases) {
  for (const { plan, ...expected } of readings) {
    assert.deepEqual(readingOf(table, plan), expected, `${table.id} ${JSON.stringify(plan)}`);
    checked++;
  }
}
assert.equal(checked, (1 + 27) + (1 + 490) + (1 + 27) + (1 + 48) + (1 + 100), 'every plan of the five bundles was compared');

// The controls: a myrtle that burned both ways, or a cut tie that still carried fire, would not match.
const bundle = cases.find(({ table }) => table.id === 'bundle');
assert.ok(bundle !== undefined);
const both = { ...bundle.table, herbs: bundle.table.herbs.map((h) => (h.kind === 'myrtle' ? { ...h, kind: 'reed' } : h)) };
assert.ok(bundle.readings.some(({ plan, ...r }) => JSON.stringify(readingOf(both, plan)) !== JSON.stringify(r)),
  'the fixture can tell a one-way myrtle from a reed');
const first = cases[0];
assert.ok(first !== undefined);
assert.equal(readingOf(first.table, { light: 'door', wet: null, cut: 'door_son' }).status, 'forgotten');
assert.equal(readingOf(first.table, { light: 'door', wet: null, cut: null }).status, 'spoiled', 'uncut, her boy burns');
