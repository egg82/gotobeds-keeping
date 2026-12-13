// What a greyed "Settle on it" still wants (#625), keyed on which pick the plan lacks: said while it is greyed, gone once
// both are picked, and left to the guide's own words on a guided puzzle.
import assert from 'node:assert/strict';
import type { CaseView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import type { Ui } from '../../src/diagnosis/draw/control';
import { drawSurface, missingLine } from '../../src/diagnosis/draw/surface';
import { EMPTY_PLAN, pickCondition, pickRemedy, readingOf, type Plan } from '../../src/diagnosis/reading';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import bryonyState from '../counter/fixtures/bryony_state.json';
import served from './fixtures/case_bryony.json';

const table = served as CaseView;
const visit = counterFrom(bryonyState as StateView).visit!;
const condition = pickCondition(EMPTY_PLAN, 'bryony_sleepless');
const remedy = pickRemedy(EMPTY_PLAN, 'sleep_tea');
const both = pickRemedy(condition, 'sleep_tea');

assert.equal(missingLine(EMPTY_PLAN, false), 'Choose which it is, and what to give.');
assert.equal(missingLine(condition, false), 'Choose what to give.');
assert.equal(missingLine(remedy, false), 'Choose which it is.');
assert.equal(missingLine(both, false), null);
assert.equal(missingLine(EMPTY_PLAN, true), null, 'a guided puzzle has the guide');

const line = (plan: Plan): string | undefined => {
  const ui: Ui = { table, plan, reading: readingOf(table, plan.marks), step: null, guided: false, locked: false, fizzled: null, act: () => undefined };
  return asFake(drawSurface(asDoc(new FakeDocument()), ui, visit, null, false, { back: () => undefined, done: () => undefined }))
    .querySelector<FakeElement>('.missing')?.text;
};
assert.equal(line(EMPTY_PLAN), 'Choose which it is, and what to give.');
assert.equal(line(condition), 'Choose what to give.');
assert.equal(line(remedy), 'Choose which it is.');
assert.equal(line(both), undefined, 'gone once Settle on it is allowed');
