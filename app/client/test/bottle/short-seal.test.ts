// A bottle that calls right but puts in something the shop has none of: the line under the reading says which, and
// Seal is greyed. Only the player's own layers count, and nothing is said before the plan reads answered.
import assert from 'node:assert/strict';
import type { BottleView } from '../../src/api';
import { drawSurface } from '../../src/bottle/draw/surface';
import { readingOf, type Plan } from '../../src/bottle/reading';
import { figure } from '../../src/counter/figure';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';
import letticeJson from './fixtures/lettice.json';

const raw = letticeJson as BottleView;
const table = { ...raw, guide: [], items: raw.items.map((i) => (i.id === 'sundew' ? { ...i, ingredient: 'sundew' } : i)) } as BottleView;
const plan = ['sundew', 'water', 'braid', 'mirror', 'honey'];
const SHORT = 'There is no sundew in stock to seal it with.';

function seal(held: number, layers: Plan = plan, t: BottleView = table): { status: string | null; greyed: boolean } {
  const hand = { plan: layers, reading: readingOf(t, layers), layers: t.layers, laid: t.laid.length, guided: false, locked: false, miss: null, step: null };
  const job = { visit: 'v', calling: 'c', title: 't', who: 'w', due: '', price: [], years: figure('3', 'x', 'Takes'), held: { sundew: held }, first: false };
  const drawn = asFake(drawSurface(asDoc(new FakeDocument()), { table: t, hand, held: job.held, act: () => undefined }, job, false,
    { back: () => undefined, done: () => undefined, firstRuns: false }, 'back room'));
  return {
    status: drawn.querySelector<FakeElement>('.bt-status')?.text ?? null,
    greyed: drawn.querySelector<FakeElement>('[data-key="seal"]')!.attrs['aria-disabled'] === 'true',
  };
}

assert.equal(readingOf(table, plan).status, 'answered');
assert.deepEqual(seal(1), { status: 'Seal it now and the call takes hold.', greyed: false });
assert.deepEqual(seal(0), { status: SHORT, greyed: true });
assert.deepEqual(seal(0, plan.slice(0, 2)), { status: 'Not what the calling asks for yet.', greyed: false }, 'no hint before it reads answered');
assert.equal(seal(0, plan, { ...table, laid: ['sundew'] }).greyed, false, 'a laid layer uses nothing up');
assert.deepEqual(seal(0, plan, { ...table, everyday: true }), { status: null, greyed: false }, 'an unguided folk bottle is not told whether it is right');
