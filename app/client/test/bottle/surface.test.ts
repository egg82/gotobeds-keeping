// The bottle surface's rules and words, and the back room's slip for it, from answers captured off the real API over the
// shipped content (fixtures/capture.py): the night Wat's First bottle is owed, the two hand-made tables the rules are driven
// with, and the state after the calling back.
import assert from 'node:assert/strict';
import type { BottleView, CommandResult, StateView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { allows, currentStep, isTarget, type Hand } from '../../src/bottle/guide';
import { readingOf, type Plan } from '../../src/bottle/reading';
import { captionOf, comesOf, goalOf, statusOf } from '../../src/bottle/words';
import { drawSurface } from '../../src/bottle/draw/surface';
import { figure } from '../../src/counter/figure';
import { FakeDocument, asDoc, asFake, closingOf, type FakeElement } from '../dom';
import firstJson from './fixtures/first.json';
import letticeJson from './fixtures/lettice.json';
import nightJson from './fixtures/call_night.json';
import calledJson from './fixtures/called.json';

const first = firstJson as BottleView;
const lettice = letticeJson as BottleView;
const night = nightJson as StateView;
const called = calledJson as CommandResult;

function hand(table: BottleView, plan: Plan, guided: boolean): Hand {
  return { plan, reading: readingOf(table, plan), layers: table.layers, guided, locked: false, miss: null,
    step: guided ? currentStep(table.guide, plan) : null };
}

// The slip says the night and the years, from the API's preview, and the seal step names the price again. Its words are the
// shipped case's, read from the night's listing.
const [slip] = backRoomFrom(night).callings;
const [work] = night.call_work;
assert.ok(slip !== undefined && work !== undefined);
assert.deepEqual([slip.kind, slip.visit, slip.calling, slip.title, slip.who, slip.workable],
  ['call', work.visit, work.calling, work.name, work.villager.name, work.workable]);
assert.deepEqual(slip.price.slice(0, 2), [figure(`${work.hours} h`, `Takes ${work.hours} hours`, 'Takes'), figure(`−${work.years} years`, `Costs ${work.years} years`)]);
assert.deepEqual(slip.years, figure(`−${work.years} years`, `Sealing it costs ${work.years} years`, 'Sealing'));
assert.deepEqual(backRoomFrom(called.state).callings, [], 'called: the slip leaves the table');
assert.equal(called.state.costs.years_spent, night.costs.years_spent + work.years);
assert.deepEqual(called.state.wall.filter((r) => r.ring === work.ring).map((r) => r.due), [null], 'the ring hangs with no due date');

// The First: only the water, then only the honey, then only the seal; nothing else acts.
const start = hand(first, [], true);
assert.ok(allows(start, { kind: 'add', item: 'water' }) && isTarget(start, { kind: 'add', item: 'water' }));
assert.ok(!allows(start, { kind: 'add', item: 'honey' }) && !allows(start, { kind: 'seal' }));
const watered = hand(first, ['water'], true);
assert.ok(allows(watered, { kind: 'add', item: 'honey' }) && !allows(watered, { kind: 'add', item: 'salt' }));
const ready = hand(first, ['water', 'honey'], true);
assert.equal(ready.step?.act, 'seal');
assert.ok(allows(ready, { kind: 'seal' }) && !allows(ready, { kind: 'undo' }));

// A teach guides only the sundew under the call, then steps back.
const teach = hand(lettice, [], true);
assert.ok(allows(teach, { kind: 'add', item: 'sundew' }) && !allows(teach, { kind: 'add', item: 'water' }));
const taught = hand(lettice, ['sundew'], true);
assert.equal(taught.step, null);
assert.ok(allows(taught, { kind: 'add', item: 'salt' }) && allows(taught, { kind: 'undo' }) && !isTarget(taught, { kind: 'seal' }));

// Unguided: any unused item goes in until the bottle is full; the seal and Take out need a layer.
const free = hand(first, [], false);
assert.ok(allows(free, { kind: 'add', item: 'honey' }) && !allows(free, { kind: 'seal' }) && !allows(free, { kind: 'undo' }));
const full = hand(first, ['honey', 'water'], false);
assert.ok(!allows(full, { kind: 'add', item: 'salt' }) && !allows(full, { kind: 'add', item: 'water' }) && allows(full, { kind: 'seal' }));
assert.ok(!allows({ ...free, locked: true }, { kind: 'add', item: 'water' }));

// The words read the bottle live: each layer's call, who comes, the goal, the verdict.
const r = readingOf(lettice, ['sundew', 'water', 'braid']);
assert.deepEqual([0, 1, 2].map((i) => captionOf(lettice, r, i)),
  ['opens the way into the fen', 'calls drowned, angry', 'calls jory and lettice, angry']);
assert.equal(comesOf(lettice, r), 'Jory and lettice come, angry.');
assert.equal(comesOf(lettice, readingOf(lettice, ['water'])), 'Nothing comes. Drowned stays in the fen.');
assert.equal(comesOf(lettice, readingOf(lettice, ['honey'])), 'Nothing comes. The bottle is only a bottle.');
assert.equal(captionOf(lettice, readingOf(lettice, ['honey']), 0), 'does nothing');
assert.equal(goalOf(lettice), 'Jory comes alone, gentle.');
assert.equal(goalOf({ ...lettice, comes: ['jory', 'lettice'], gentle: false }), 'Jory and lettice come, angry, and no one else.');
assert.equal(statusOf(lettice, readingOf(lettice, ['sundew', 'water', 'braid', 'mirror', 'honey'])), 'Seal it now and the call takes hold.');
assert.equal(statusOf(lettice, r), 'Not what the calling asks for yet.');

// An everyday bottle reads what it catches, in folk words, and never "calls".
{
  const crock = { ...first, everyday: true };
  const caught = readingOf(crock, ['water']);
  assert.equal(captionOf(crock, caught, 0), 'catches band, angry');
  assert.equal(comesOf(crock, caught), 'It catches band, angry.');
  assert.equal(comesOf(crock, readingOf(crock, ['honey'])), 'It catches nothing. The crock is only a crock.');
  assert.equal(goalOf(crock), 'Catch band and nothing else, gentle.');
  assert.equal(statusOf(crock, readingOf(crock, ['water', 'honey'])), 'Seal it now and it is made up the way folk make it.');
  assert.equal(statusOf(crock, caught), 'That is not how folk make it yet.');
}

// A folk bottle with no guided First gives no verdict; a seal that misses is answered by the asker's line alone.
{
  const folk = { ...first, everyday: true, guide: [] };
  const wrong = hand(folk, ['water'], false);
  assert.equal(statusOf(folk, wrong.reading), null);
  const job = { visit: slip.visit, calling: 'first', title: slip.title, who: slip.who, due: '', price: [], years: figure('1 h', 'Takes 1 hour', 'Takes'), held: {} };
  const leave = { back: () => undefined, done: () => undefined, firstRuns: false };
  const drawn = (miss: Hand['miss']) => asFake(drawSurface(asDoc(new FakeDocument()),
    { table: folk, hand: { ...wrong, miss }, held: {}, act: () => undefined }, job, false, leave, 'counter'));
  assert.equal(drawn(null).querySelector<FakeElement>('.bt-status'), null);
  assert.equal(drawn(null).querySelector<FakeElement>('.bt-miss'), null);
  const line = { id: 'x_miss', speaker: { kind: 'villager' as const, id: 'hob', name: 'Hob' }, mood: 'neutral', figures: [], spans: [{ text: 'Not so.', points_at: [], cue: null }] };
  const said = drawn(line);
  assert.equal(said.querySelector<FakeElement>('.bt-status'), null);
  assert.equal(said.querySelector<FakeElement>('.bt-miss')?.text, 'Hob: Not so.');
}

// Sealed, the First ends on its one line and the one control back to the room.
{
  const job = { visit: slip.visit, calling: 'first', title: slip.title, who: slip.who, due: '', price: [], years: slip.years, held: {} };
  const sealed = { ...hand(first, ['water', 'honey'], true), locked: true, step: null };
  const left: string[] = [];
  const page = asFake(drawSurface(asDoc(new FakeDocument()), { table: first, hand: sealed, held: {}, act: () => undefined }, job, true,
    { back: () => left.push('back'), done: () => left.push('done'), firstRuns: true }, 'back room'));
  assert.deepEqual(closingOf(page), { line: first.done, shape: ['p', 'button'], live: ['Back to the back room'] });
  page.querySelector<FakeElement>('[data-key="leave"]')!.click();
  assert.deepEqual(left, ['done']);
}
