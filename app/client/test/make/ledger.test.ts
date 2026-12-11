// What a ledger note says and offers, and what setting a remedy aside comes to, from the API's captured answers.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { callBackWhen, drawLedger, noteOf } from '../../src/counter/talk/ledger';
import { asDoc, asFake, FakeDocument } from '../dom';
import wilfAfterNext from '../counter/fixtures/wilf_after_next.json';
import promised from '../diagnosis/fixtures/serve_promised.json';
import eelAfternoon from './fixtures/eel_afternoon.json';
import madeForShelf from './fixtures/made_for_shelf.json';
import madeTea from './fixtures/made_tea.json';
import teaAfternoon from './fixtures/tea_afternoon.json';
import orderedCart from '../source/fixtures/ordered_cart.json';

// Put off undiagnosed: the villager and the date, nothing owed and nothing to set aside; it can still be turned down.
const putOff = noteOf((wilfAfterNext as CommandResult).state.ledger[0]!);
assert.deepEqual(putOff, { visit: 'bryony_gran_tired', who: 'Bryony Teale', owes: null, needs: [], due: 'By Saturday 14 February', aside: null,
  decline: { kind: 'decline', payload: { visit: 'bryony_gran_tired' } }, letGo: null, asked: null, terms: [], short: null });
// With no counter time left before it falls due, the note says so, keyed on the API's field.
const lateEntry = { ...(wilfAfterNext as CommandResult).state.ledger[0]!, no_counter_time: true };
assert.equal(noteOf(lateEntry).short, 'No counter time is left before this falls due.');

// Diagnosed, the tea not made yet: what is owed and nothing else.
const owed = noteOf((promised as CommandResult).state.ledger[0]!);
assert.deepEqual([owed.owes, owed.aside], ['Sleep tea owed', null]);
assert.deepEqual(noteOf((teaAfternoon as StateView).ledger[0]!).aside, null, 'nothing on the shelf to set aside before the tea is made');

// Made for the shelf: one tap sets one aside, free, naming the visit.
const shelved = (madeForShelf as CommandResult).state;
const shelf = noteOf(shelved.ledger[0]!, shelved.day);
assert.deepEqual(shelf, {
  visit: 'bryony_gran_tired', who: 'Bryony Teale', owes: 'Sleep tea owed', needs: [], due: 'By Saturday 14 February',
  aside: { kind: 'set_aside', payload: { visit: 'bryony_gran_tired' } }, decline: null, letGo: { visit: 'bryony_gran_tired', first: 'Bryony', view: { promise_broken: true, ring: null } }, asked: null, terms: [],
  short: null,
});
const actions = (ledger: StateView['ledger']): string[] => {
  const wall = asFake(drawLedger(asDoc(new FakeDocument()), ledger, () => {}));
  return wall.all().flatMap((e) => (e.dataset['action'] === undefined ? [] : [e.dataset['action']]));
};
assert.deepEqual(actions(shelved.ledger), ['set_aside', 'let_it_go']);

// Owed with none on the shelf and the valerian gone to the cart: the note says what the tea needs and where it comes
// from, the first source the API lists (#576). Built from `needs`, so another ingredient or source changes the line.
const cartEntry = (orderedCart as CommandResult).state.ledger[0]!;
assert.deepEqual(noteOf(cartEntry).needs, ["Needs valerian · Ebba's herb bed, afternoons"]);
const noteText = asFake(drawLedger(asDoc(new FakeDocument()), [cartEntry], () => {})).all().filter((e) => e.className === 'needs').map((e) => e.text);
assert.deepEqual(noteText, ["Needs valerian · Ebba's herb bed, afternoons"]);
const fromBryony = { ...cartEntry.needs[0]!, sources: cartEntry.needs[0]!.sources.filter((s) => s.kind === 'trade') };
assert.deepEqual(noteOf({ ...cartEntry, needs: [fromBryony] }).needs, ['Needs valerian · Traded by Bryony'], 'the first source listed names the line');
assert.deepEqual(noteOf({ ...cartEntry, needs: [] }).needs, [], 'nothing needed, nothing said');
assert.deepEqual(noteOf({ ...cartEntry, needs: [{ ...cartEntry.needs[0]!, short: 0 }] }).needs, ['Uses valerian'],
  'the stock covers it: the note says what it uses, keyed on short');
const comfreyShort = { ...cartEntry.needs[0]!, ingredient: { id: 'comfrey', name: 'Comfrey', icon: null }, short: 1 };
assert.deepEqual(noteOf({ ...cartEntry, needs: [{ ...cartEntry.needs[0]!, short: 0 }, comfreyShort] }).needs,
  ["Needs comfrey · Ebba's herb bed, afternoons"], 'a needs line lists only what is missing');

// Made for her: the note says whom it was made for and when she calls back for it, and offers nothing: her return takes it.
const made = (madeTea as CommandResult).state;
const ready = noteOf(made.ledger[0]!, made.day);
assert.deepEqual([ready.owes, ready.due, ready.aside], ['Sleep tea, made for Bryony', 'Bryony calls back for it this afternoon.', null]);
assert.deepEqual(actions(made.ledger), []);
assert.equal(counterFrom(made).stock.some((s) => s.id === 'sleep_tea'), false, 'set aside, it is off the shelf');

// When a villager calls back, from the slot the API names and today's day number.
const back = made.ledger[0]!.calls_back!;
assert.equal(callBackWhen(back, back.day.day), `this ${back.slot}`);
assert.equal(callBackWhen({ ...back, slot: 'morning' }, back.day.day - 1), 'tomorrow morning');
assert.equal(callBackWhen({ ...back, slot: 'morning' }, back.day.day - 3), `on ${back.day.weekday.charAt(0).toUpperCase()}${back.day.weekday.slice(1)} morning`);

// A want's note turns it down by what the player gives up, from the want's own `decline`; the commission's stays "Turn it down".
const want = counterFrom(eelAfternoon as StateView).wants[0]!;
const wantWall = asFake(drawLedger(asDoc(new FakeDocument()), [], () => {}, [want]));
const button = wantWall.all().find((e) => e.dataset['action'] === 'note_decline')!;
assert.equal(button.text, 'Leave them unsalted');
