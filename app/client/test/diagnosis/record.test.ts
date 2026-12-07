// A feature naming a case family (#770) gets the family's grimoire record on a row of its own under it: what was asked
// and what it came to, or one line while nothing is written; a feature with no family gets no such row.
import assert from 'node:assert/strict';
import type { CaseView } from '../../src/api';
import type { Ui } from '../../src/diagnosis/draw/control';
import { NO_RECORD_LINE, drawTable } from '../../src/diagnosis/draw/table';
import { EMPTY_PLAN, readingOf } from '../../src/diagnosis/reading';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import served from './fixtures/case_bryony.json';

const plain = served as CaseView;
const [first, second] = plain.features;
assert.ok(first !== undefined && second !== undefined);
const written = { day: 30, month: 3, day_of_month: 3, weekday: 'thursday', years_ahead: 0, feast: null, village_names: [], moon: null,
  events: [], closed: [], season: null, weather: null };
const ui = (table: CaseView): Ui =>
  ({ table, plan: EMPTY_PLAN, reading: readingOf(table, {}), step: null, guided: false, locked: false, act: () => undefined });
const rows = (table: CaseView): FakeElement[] =>
  asFake(drawTable(asDoc(new FakeDocument()), ui(table))).all().filter((e) => e.className === 'dx-record-row');

assert.equal(rows(plain).length, 0, 'no family, no record row');

const empty: CaseView = { ...plain, features: [first, { ...second, record: { asked: null, written: null, record: null } }] };
const [none] = rows(empty);
assert.equal(rows(empty).length, 1);
assert.equal(none?.text, `Grimoire${NO_RECORD_LINE}`);

const full: CaseView = { ...plain, features: [first, { ...second, record: { asked: 'He asked for a compress.', written,
  record: { lines: ['Found: Rheumatism', 'Made up willow-bark tea.'] } } }] };
const [kept] = rows(full);
assert.equal(kept?.text, 'Grimoire, ThuHe asked for a compress.Found: RheumatismMade up willow-bark tea.');
