// The forgetting surface's rules and words, and the back room's slip for it, from answers captured off the real API over
// the shipped content (fixtures/capture.py): the night Lettice's forgetting is owed, the hand-made table the rules are driven
// with, and the state after it is burnt.
import assert from 'node:assert/strict';
import type { CommandResult, ForgettingView, StateView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { oneWay } from '../../src/forgetting/draw/bundle';
import { after, allows, currentStep, isTarget, retiedBy, type Hand } from '../../src/forgetting/guide';
import { readingOf, type Plan } from '../../src/forgetting/reading';
import { captionOf, goalOf, priceOf, statusOf } from '../../src/forgetting/words';
import { drawSurface } from '../../src/forgetting/draw/surface';
import { figure } from '../../src/counter/figure';
import { said, shown } from '../figures';
import { FakeDocument, asDoc, asFake, closingOf, type FakeElement } from '../dom';
import tableJson from './fixtures/first.json';
import nightJson from './fixtures/forget_night.json';
import forgottenJson from './fixtures/forgotten.json';

const table = tableJson as ForgettingView;
const night = nightJson as StateView;
const forgotten = forgottenJson as CommandResult;
const NONE: Plan = { light: null, wet: null, cut: null };

function hand(plan: Plan, guided: boolean): Hand {
  return { plan, reading: readingOf(table, plan), guided, locked: false, miss: null, memories: 1,
    step: guided ? currentStep(table.guide, plan) : null };
}

// The slip names the night and the fewest memories, and opens while the rules allow. Its words are the shipped case's,
// read from the night's listing.
const [slip] = backRoomFrom(night).forgettings;
const [work] = night.forget_work;
assert.ok(slip !== undefined && work !== undefined);
assert.deepEqual([slip.kind, slip.visit, slip.forgetting, slip.title, slip.workable, slip.blanks],
  ['forget', work.visit, work.forgetting, 'A forgetting', work.workable, work.blanks]);
assert.equal(slip.who, night.ledger.find((e) => e.visit === work.visit)?.villager.name);
assert.deepEqual(slip.price.slice(0, 2), ['Takes the night', figure(`${work.fewest} memory`, `Costs at least ${work.fewest} memory`, 'At least')]);
assert.deepEqual(backRoomFrom(forgotten.state).forgettings, [], 'burnt: the slip leaves the table');
assert.equal(forgotten.state.costs.memories_spent, night.costs.memories_spent + work.fewest);
const greyed = { ...night, forget_work: night.forget_work.map((w) => ({ ...w, workable: false, short_of_memories: true })) };
assert.deepEqual(backRoomFrom(greyed).forgettings.map((f) => [f.workable, f.short]),
  [[false, ['You have too few memories to give for it.']]], 'too few memories greys the slip, saying why');
assert.ok(slip.price.includes('Uses sage and bog myrtle') && slip.short.length === 0, 'the sage and bog myrtle the bundle binds are priced');
const noHerbs = { ...night, forget_work: night.forget_work.map((w) => ({ ...w, workable: false, needs: w.needs.map((n) => ({ ...n, short: 1 })) })) };
const [bare] = backRoomFrom(noHerbs).forgettings;
assert.deepEqual([bare?.price.includes('Uses sage'), bare?.short], [false, ["Needs sage and bog myrtle · Ebba's herb bed, from Monday"]],
  'a plant not held greys the slip, saying where it comes from');

// Guided: light the door, cut its tie to her boy, then light the bundle; nothing else acts.
const start = hand(NONE, true);
assert.ok(allows(table, start, { kind: 'light', herb: 'door' }) && isTarget(start, { kind: 'light', herb: 'door' }));
assert.ok(!allows(table, start, { kind: 'light', herb: 'son' }) && !allows(table, start, { kind: 'commit' }));
const lit = hand({ ...NONE, light: 'door' }, true);
assert.ok(allows(table, lit, { kind: 'cut', tie: 'door_son' }) && !allows(table, lit, { kind: 'cut', tie: 'door_wed' }));
assert.ok(!allows(table, lit, { kind: 'commit' }) && !allows(table, lit, { kind: 'clear' }));
const ready = hand({ light: 'door', wet: null, cut: 'door_son' }, true);
assert.equal(currentStep(table.guide, ready.plan)?.act, 'commit');
assert.ok(allows(table, ready, { kind: 'commit' }));
assert.ok(!allows(table, { ...ready, memories: 0 }, { kind: 'commit' }), 'no memory to give: lighting is not offered');
assert.ok(!allows(table, hand({ ...NONE, light: 'door' }, false), { kind: 'commit' }), 'a plan that burns her boy is not offered');

// Unguided: any herb lights and any tie cuts; moss is never wetted; tapping again takes it back.
const free = hand(NONE, false);
assert.ok(allows(table, free, { kind: 'light', herb: 'wed' }) && !allows(table, free, { kind: 'wet', herb: 'wed' }));
assert.ok(!allows(table, free, { kind: 'commit' }) && !allows(table, free, { kind: 'clear' }));
assert.deepEqual(after(after(NONE, { kind: 'light', herb: 'door' }), { kind: 'light', herb: 'door' }), NONE);
assert.ok(!allows(table, { ...free, locked: true }, { kind: 'light', herb: 'door' }));

// The words: each herb's caption, the goal, the verdict and the price naming the labels that go blank.
const uncut = readingOf(table, { ...NONE, light: 'door' });
assert.deepEqual(table.herbs.map((h) => captionOf(table, { ...NONE, light: 'door' }, uncut, h.id)), ['kept', 'lit · burns', 'burns']);
assert.deepEqual(table.herbs.map((h) => captionOf(table, NONE, readingOf(table, NONE), h.id)), ['never burns', '', '']);
assert.equal(goalOf(table), 'Forget the door. Keep the son.');
assert.equal(goalOf({ ...table, everyday: true }), null, 'a smoke states no goal: the asker says what the room needs');
assert.equal(statusOf(table, uncut, true), 'The son would burn.');
assert.equal(statusOf(table, readingOf(table, ready.plan), true), 'Lighting this forgets the door.');
assert.equal(statusOf(table, readingOf(table, { ...NONE, light: 'wed' }), true), "It won't catch: moss and a wetted herb never burn.");
assert.equal(shown(priceOf(1, ['Tea'])), '−1 memory · The label on Tea goes blank until you make it again');
assert.equal(shown(priceOf(2, ['Tea', 'Salve', 'Broth'])), '−2 memories · The labels on Tea and Salve go blank until you make them again');
assert.equal(shown(priceOf(3, ['Tea'])), '−3 memories · Have 1');
assert.equal(said(priceOf(3, ['Tea'])), 'Costs 3 memories. You have only 1 to give');
assert.equal(shown(priceOf(0, ['Tea'])), 'A memory of your own goes for each herb that burns');

// The drawing: herbs never sit on one another, and a myrtle's thread is one-way from the herb it catches from.
const places = table.herbs.map((h) => [h.x, h.y].join());
assert.equal(new Set(places).size, places.length);
assert.ok(table.height > Math.max(...table.herbs.map((h) => h.y)), 'the bundle reaches below its lowest herb');
const [doorSon] = table.ties;
assert.ok(doorSon !== undefined);
assert.deepEqual(oneWay(table, doorSon), ['door', 'son']);
assert.equal(oneWay(table, { id: 'x', herbs: ['door', 'wed'] }), null);

// A second cut closes the first tie again, and says so: the rules panel names the one cut, and the tie closed is the one pulsed.
assert.equal(retiedBy({ ...NONE, cut: 'door_son' }, { kind: 'cut', tie: 'door_wed' }), 'door_son');
assert.equal(retiedBy({ ...NONE, cut: 'door_son' }, { kind: 'cut', tie: 'door_son' }), null);
assert.equal(retiedBy(NONE, { kind: 'cut', tie: 'door_son' }), null);
assert.equal(retiedBy({ ...NONE, cut: 'door_son' }, { kind: 'clear' }), null);
{
  const job = { visit: 'v', forgetting: 'first', title: 't', who: 'w', due: '', price: [], blanks: [], first: false };
  const lines = (t: ForgettingView): string[] => asFake(drawSurface(asDoc(new FakeDocument()), { table: t, hand: hand(NONE, false), act: () => undefined }, job, false,
    { back: () => undefined, done: () => undefined, firstRuns: false }, 'back room')).querySelector<FakeElement>('details.rules')!.all().filter((e) => e.tag === 'li').map((li) => li.text);
  assert.ok(lines(table).some((l) => l.includes('One cut at a time')));
  assert.ok(!lines({ ...table, ties: table.ties.slice(0, 1) }).some((l) => l.includes('One cut at a time')));
}

// Burnt, the First ends on its one line and the one control back to the room.
{
  const job = { visit: slip.visit, forgetting: 'first', title: slip.title, who: slip.who, due: '', price: [], blanks: [], first: true };
  const burnt = { ...hand({ light: 'door', wet: null, cut: 'door_son' }, true), locked: true, step: null };
  const left: string[] = [];
  const page = asFake(drawSurface(asDoc(new FakeDocument()), { table, hand: burnt, act: () => undefined }, job, true,
    { back: () => left.push('back'), done: () => left.push('done'), firstRuns: true }, 'back room'));
  assert.deepEqual(closingOf(page), { line: table.done, shape: ['p', 'button'], live: ['Back to the back room'] });
  page.querySelector<FakeElement>('[data-key="leave"]')!.click();
  assert.deepEqual(left, ['done']);
}
