// The dilemma line (#762) keys on the case's `dilemma` field and two standing: never on the count alone, since an
// ordinary case read halfway also leaves two, and never before the marks narrow a dilemma to its two.
import assert from 'node:assert/strict';
import type { CaseView } from '../../src/api';
import type { Ui } from '../../src/diagnosis/draw/control';
import { DILEMMA_LINE, drawReading, saysDilemma } from '../../src/diagnosis/draw/table';
import { EMPTY_PLAN, pencil, readingOf, type Plan } from '../../src/diagnosis/reading';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import served from './fixtures/case_bryony.json';

const plain = served as CaseView;
const marked: CaseView = { ...plain, dilemma: true };
const ui = (table: CaseView, plan: Plan): Ui =>
  ({ table, plan, reading: readingOf(table, plan.marks), step: null, guided: false, locked: false, fizzled: null, act: () => undefined });
const said = (u: Ui): string | undefined =>
  asFake(drawReading(asDoc(new FakeDocument()), u)).querySelector<FakeElement>('.dilemma')?.text;

// A plan whose marks leave exactly two of the shipped case's conditions standing.
const marks = plain.features.flatMap((f) => (['yes', 'no'] as const).map((m) => pencil(EMPTY_PLAN, f.id, m)));
const two = marks.find((p) => readingOf(plain, p.marks).surviving.length === 2);
assert.ok(two !== undefined, 'some single mark leaves two standing, so the count alone could say the line');
assert.equal(plain.dilemma, false);

assert.equal(saysDilemma(ui(marked, two)), true);
assert.equal(said(ui(marked, two)), DILEMMA_LINE);
assert.equal(saysDilemma(ui(plain, two)), false, 'two standing on a case not marked dilemma says nothing');
assert.equal(said(ui(plain, two)), undefined);
assert.equal(readingOf(marked, {}).surviving.length > 2, true);
assert.equal(said(ui(marked, EMPTY_PLAN)), undefined, 'a dilemma not yet narrowed to two says nothing');
