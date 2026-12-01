// The page's reading against the Python rules: readings.json is generated from the rules over every way of marking the
// shipped case and the sample case (tests/minigames/diagnosis/test_client_readings.py keeps it true), never written by hand.
import assert from 'node:assert/strict';
import type { CaseView } from '../../src/api';
import { complete, EMPTY_PLAN, pencil, pickCondition, pickRemedy, readingOf, type Mark } from '../../src/diagnosis/reading';
import served from './fixtures/case_bryony.json';
import generated from './fixtures/readings.json';

type Generated = { table: CaseView; readings: { marks: Record<string, Mark>; ruled_out: Record<string, string[]>; surviving: string[] }[] }[];
const cases = generated as Generated;

let checked = 0;
for (const { table, readings } of cases) {
  for (const expected of readings) {
    const got = readingOf(table, expected.marks);
    assert.deepEqual({ ruled_out: got.ruledOut, surviving: got.surviving }, { ruled_out: expected.ruled_out, surviving: expected.surviving }, JSON.stringify(expected.marks));
    checked++;
  }
}
assert.equal(checked, 9 + 81, 'every way of marking each case was compared');

// The table the api serves for the shipped case is the table the readings were generated for.
const stripped = (t: CaseView) => ({ ...t, remedies: t.remedies.map((r) => ({ id: r.id, name: r.name, treats: [...r.treats].sort() })) });
assert.deepEqual(stripped(served as CaseView), stripped(cases[0]!.table));

// The control: a mirror that let `either` clash, or ignored a mark, would not match the generated readings.
const wrong = (table: CaseView, marks: Record<string, Mark>): string[] =>
  table.conditions.filter((c) => !table.features.some((f) => marks[f.id] !== undefined && c.has[f.id] !== marks[f.id])).map((c) => c.id);
assert.ok(cases.some(({ table, readings }) => readings.some((r) => wrong(table, r.marks).join() !== r.surviving.join())), 'the fixture can tell a wrong rule apart');

// Plan steps: marking again clears, naming again puts back, and nothing is checked against the truth.
const marked = pencil(EMPTY_PLAN, 'bryony_yawning', 'yes');
assert.deepEqual(marked.marks, { bryony_yawning: 'yes' });
assert.deepEqual(pencil(marked, 'bryony_yawning', 'yes').marks, {});
assert.deepEqual(pencil(marked, 'bryony_yawning', 'no').marks, { bryony_yawning: 'no' });
assert.equal(pickCondition(pickCondition(EMPTY_PLAN, 'gran_low'), 'gran_low').condition, null);
assert.equal(complete(EMPTY_PLAN), false);
assert.equal(complete(pickRemedy(pickCondition(EMPTY_PLAN, 'gran_low'), 'cordial')), true);
assert.equal(EMPTY_PLAN.condition, null, 'a step returns a new plan and leaves the old one alone');
