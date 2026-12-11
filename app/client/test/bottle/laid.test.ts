// A bottle with laid layers: they are in the plan when it opens, drawn locked, and neither Take out nor Start again
// reaches them; a guide's steps are for the layers put in on top.
import assert from 'node:assert/strict';
import type { BottleView } from '../../src/api';
import { allows, currentStep, type Hand } from '../../src/bottle/guide';
import { readingOf, type Plan } from '../../src/bottle/reading';
import { drawSurface } from '../../src/bottle/draw/surface';
import { figure } from '../../src/counter/figure';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import firstJson from './fixtures/first.json';

const first = firstJson as BottleView;
const honeyStep = first.guide[1];
const sealStep = first.guide[2];
assert.ok(honeyStep !== undefined && sealStep !== undefined);
// First's water is laid; the guide is the honey, then the seal.
const laid: BottleView = { ...first, laid: ['water'], guide: [honeyStep, sealStep] };

function hand(plan: Plan, table: BottleView = laid): Hand {
  return { plan, reading: readingOf(table, plan), layers: table.layers, laid: table.laid.length, guided: false, locked: false,
    miss: null, step: null };
}

const opened = hand(['water']);
assert.ok(!allows(opened, { kind: 'undo' }) && !allows(opened, { kind: 'clear' }), 'a laid layer is not taken out');
assert.ok(allows(opened, { kind: 'add', item: 'honey' }) && !allows(opened, { kind: 'add', item: 'water' }));
const added = hand(['water', 'honey']);
assert.ok(allows(added, { kind: 'undo' }) && allows(added, { kind: 'clear' }) && allows(added, { kind: 'seal' }));
assert.ok(allows(hand([], first), { kind: 'add', item: 'honey' }) && !allows(hand([], first), { kind: 'undo' }), 'control: nothing laid, nothing to take out');

assert.equal(currentStep(laid.guide, ['water'], 1)?.item, 'honey', 'the guide starts past the laid layer');
assert.equal(currentStep(laid.guide, ['water', 'honey'], 1)?.act, 'seal');
assert.equal(currentStep(laid.guide, ['water'], 0)?.item, 'honey', 'control: counted from the bottom the laid layer would not match the first step');
assert.notEqual(currentStep(laid.guide, ['water', 'honey'], 0)?.act, 'seal');

const job = { visit: 'v', calling: 'first', title: 't', who: 'w', due: '', price: [], years: figure('1 h', 'Takes 1 hour', 'Takes'), held: {}, first: false };
const leave = { back: () => undefined, done: () => undefined, firstRuns: false };
const drawn = (table: BottleView, plan: Plan) => asFake(drawSurface(asDoc(new FakeDocument()),
  { table, hand: hand(plan, table), held: {}, act: () => undefined }, job, false, leave, 'back room'));
const rows = drawn(laid, ['water', 'honey']).querySelectorAll<FakeElement>('.bt-layer');
assert.equal(rows.length, laid.layers);
const marked = rows.filter((r) => r.dataset['laid'] === 'true');
assert.equal(marked.length, 1);
assert.match(marked[0]?.text ?? '', /Water.*already in/);
assert.equal(drawn(first, ['water', 'honey']).querySelectorAll<FakeElement>('.bt-layer').filter((r) => r.dataset['laid'] === 'true').length, 0,
  'control: a bottle with nothing laid draws none locked');
