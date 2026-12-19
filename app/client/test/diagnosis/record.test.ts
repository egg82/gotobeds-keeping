// An evidence-only feature (#770: one the server sends a case family's record for) is no row of the grid: no marks and
// no cells, only a panel under the grid with its name and the family's grimoire record, what was asked and what it came
// to, or one line while nothing is written. A feature with no record stays a markable row.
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
  ({ table, plan: EMPTY_PLAN, reading: readingOf(table, {}), step: null, guided: false, locked: false, fizzled: null, act: () => undefined });
const drawn = (table: CaseView): FakeElement[] => asFake(drawTable(asDoc(new FakeDocument()), ui(table))).all();
const panels = (table: CaseView): FakeElement[] => drawn(table).filter((e) => e.className === 'dx-record');
const markRows = (table: CaseView): number => drawn(table).filter((e) => e.className.startsWith('feature')).length;
const marksFor = (table: CaseView, id: string): number =>
  drawn(table).filter((e) => e.dataset['control']?.startsWith(`mark:${id}:`) === true).length;

assert.equal(panels(plain).length, 0, 'no record, no panel');
assert.equal(markRows(plain), 2);
assert.equal(marksFor(plain, second.id), 2, 'a markable row has Yes and No');

const empty: CaseView = { ...plain, features: [first, { ...second, record: { asked: null, written: null, record: null } }] };
const [none] = panels(empty);
assert.equal(panels(empty).length, 1);
assert.equal(none?.text, `${second.name}Grimoire${NO_RECORD_LINE}`);
assert.equal(markRows(empty), 1, 'the evidence row is no row of the grid');
assert.equal(marksFor(empty, second.id), 0, 'and has no marks');

const full: CaseView = { ...plain, features: [first, { ...second, record: { asked: 'He asked for a compress.', written,
  record: { lines: ['Found: Rheumatism', 'Made up willow-bark tea.'] } } }] };
const [kept] = panels(full);
assert.equal(kept?.text, `${second.name}Grimoire, Thu 3 MarHe asked for a compress.Found: RheumatismMade up willow-bark tea.`);

// Every part of the grid says its table role, the corner included, so each heading still counts over its own column when a
// phone lays the rows out as blocks.
const rowRoles = drawn(plain).filter((e) => e.tag === 'tr').map((tr) => tr.kids.map((k) => (typeof k === 'string' ? k : k.attrs['role'])));
const across = plain.conditions.length;
assert.deepEqual(rowRoles, [['cell', ...Array<string>(across).fill('columnheader')],
  ...plain.features.map(() => ['rowheader', ...Array<string>(across).fill('cell')])]);
assert.deepEqual(drawn(plain).filter((e) => ['table', 'thead', 'tbody', 'tr'].includes(e.tag)).map((e) => e.attrs['role']),
  ['table', 'rowgroup', 'row', 'rowgroup', ...plain.features.map(() => 'row')]);
