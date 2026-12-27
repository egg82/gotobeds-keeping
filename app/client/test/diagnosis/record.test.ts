import assert from 'node:assert/strict';
import type { CaseView } from '../../src/api';
import type { Ui } from '../../src/diagnosis/draw/control';
import { drawTable } from '../../src/diagnosis/draw/table';
import { EMPTY_PLAN, readingOf } from '../../src/diagnosis/reading';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import served from './fixtures/case_bryony.json';

const plain = served as CaseView;
const ui = (table: CaseView): Ui =>
  ({ table, plan: EMPTY_PLAN, reading: readingOf(table, {}), step: null, guided: false, locked: false, fizzled: null, act: () => undefined });
const drawn = (table: CaseView): FakeElement[] => asFake(drawTable(asDoc(new FakeDocument()), ui(table))).all();
// Every part of the grid says its table role, the corner included, so each heading still counts over its own column when a
// phone lays the rows out as blocks.
const rowRoles = drawn(plain).filter((e) => e.tag === 'tr').map((tr) => tr.kids.map((k) => (typeof k === 'string' ? k : k.attrs['role'])));
const across = plain.conditions.length;
assert.deepEqual(rowRoles, [['cell', ...Array<string>(across).fill('columnheader')],
  ...plain.features.map(() => ['rowheader', ...Array<string>(across).fill('cell')])]);
assert.deepEqual(drawn(plain).filter((e) => ['table', 'thead', 'tbody', 'tr'].includes(e.tag)).map((e) => e.attrs['role']),
  ['table', 'rowgroup', 'row', 'rowgroup', ...plain.features.map(() => 'row')]);
