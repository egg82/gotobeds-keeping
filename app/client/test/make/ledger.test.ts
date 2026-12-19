// What a ledger note says and offers, and what setting a remedy aside comes to, from the API's captured answers.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { promisedText } from '../../src/counter/time/letgo';
import { counterFrom } from '../../src/counter/facts';
import { callBackWhen, drawLedger, noteOf } from '../../src/counter/talk/ledger';
import { asDoc, asFake, FakeDocument } from '../dom';
import commissionDue from '../counter/fixtures/state_commission_due_today.json';
import promised from '../diagnosis/fixtures/serve_promised.json';
import eelAfternoon from './fixtures/eel_afternoon.json';
import madeForShelf from './fixtures/made_for_shelf.json';
import madeTea from './fixtures/made_tea.json';
import teaAfternoon from './fixtures/tea_afternoon.json';
import orderedCart from '../source/fixtures/ordered_cart.json';
import callNight from '../bottle/fixtures/call_night.json';
import releaseNight from '../unthreading/fixtures/release_night.json';

// Put off undiagnosed: the villager, not answered yet, and the date; nothing to set aside, and it can still be turned down.
const putOff = noteOf((commissionDue as StateView).ledger[0]!);
assert.deepEqual(putOff, { visit: 'lettice_son_walks', who: 'Lettice Crane', owes: 'Not answered yet', needs: [], due: 'By Sunday 8 March', aside: null,
  move: null, cartNext: null, cartMissed: null,
  decline: { kind: 'decline', payload: { visit: 'lettice_son_walks' } }, letGo: null, asked: null, terms: [], short: null });
// With no counter time left before it falls due, the note says so, keyed on the API's field.
const lateEntry = { ...(commissionDue as StateView).ledger[0]!, no_counter_time: true };
assert.equal(noteOf(lateEntry).short, 'No counter time is left before this falls due.');
// With the book away to the due day and the recipe not known by heart, it says when the book comes back, as the mortar sheet does.
const bookEntry = { ...lateEntry, no_counter_time: false, book_away: lateEntry.due };
assert.equal(noteOf(bookEntry).short, "The county has Ebba's recipe book until Sunday 8 March. You don't know this one by heart.");
assert.equal(noteOf(bookEntry, 0, true).short, "The county has the recipe book until Sunday 8 March. You don't know this one by heart.");
// With the recipe not known before the due day, it says so, keyed on the API's field.
const unknownEntry = { ...(commissionDue as StateView).ledger[0]!, not_known_in_time: true };
assert.equal(noteOf(unknownEntry).short, "You won't know how to make this before it's due, so you can't promise it.");

// A releasing promised at its diagnosis is owed like a keeping (#1100), and one that frees part of it says that part.
assert.equal(noteOf((releaseNight as StateView).ledger[0]!).owes, "Releasing Maud's nights");
// A calling back owed is titled by what the patron left with the shop, keyed on the API's `left_with_you` (#1100).
assert.equal(noteOf((callNight as StateView).ledger[0]!).owes, "The mare's browband to call back");

// A calling back with nothing left with the shop, a keeping and a forgetting say what the API's promise says.
const callEntry = (callNight as StateView).ledger[0]!;
const promise = (kind: NonNullable<StateView['ledger'][number]['promise']>['kind'], phrase: string) => ({ kind, phrase });
const moss = { ...callEntry, left_with_you: null, promise: promise('calling', "calling back Moss, Hob's dog") };
assert.equal(noteOf(moss).owes, "Calling back Moss, Hob's dog");
assert.equal(noteOf({ ...callEntry, left_with_you: null, calls: null, works: 'kit', promise: promise('keeping', "Kit's keeping") }).owes, "Kit's keeping owed");
const forgot = { ...callEntry, left_with_you: null, calls: null, forgets: 'x', promise: promise('forgetting', 'forgetting her brother') };
assert.equal(noteOf(forgot).owes, 'Forgetting her brother');
assert.equal(promisedText(moss), "calling back Moss, Hob's dog · ");
assert.equal(promisedText({ ...callEntry, left_with_you: null, calls: null, promise: null }), '');

// Diagnosed, the tea not made yet: what is owed and nothing else.
const owed = noteOf((promised as CommandResult).state.ledger[0]!);
assert.deepEqual([owed.owes, owed.aside], ['Sleep tea owed', null]);
assert.deepEqual(noteOf((teaAfternoon as StateView).ledger[0]!).aside, null, 'nothing on the shelf to set aside before the tea is made');

// Made for the shelf: one tap sets one aside, free, naming the visit.
const shelved = (madeForShelf as CommandResult).state;
const shelf = noteOf(shelved.ledger[0]!, shelved.day);
assert.deepEqual(shelf, {
  visit: 'bryony_gran_tired', who: 'Bryony Teale', owes: 'Sleep tea owed', needs: [], due: 'By Saturday 14 February',
  aside: { kind: 'set_aside', payload: { visit: 'bryony_gran_tired' } }, move: null, cartNext: null, cartMissed: null, decline: null, letGo: null, asked: null, terms: [],
  short: null,
});
const actions = (ledger: StateView['ledger']): string[] => {
  const wall = asFake(drawLedger(asDoc(new FakeDocument()), ledger, () => {}));
  return wall.all().flatMap((e) => (e.dataset['action'] === undefined ? [] : [e.dataset['action']]));
};
assert.deepEqual(actions(shelved.ledger), ['set_aside']);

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
assert.equal(callBackWhen(back, back.day.day), 'this afternoon');
assert.equal(callBackWhen({ ...back, slot: 'morning' }, back.day.day - 1), 'tomorrow morning');
assert.equal(callBackWhen({ ...back, slot: 'morning' }, back.day.day - 3), `on ${back.day.weekday.charAt(0).toUpperCase()}${back.day.weekday.slice(1)} morning`);

// A want's note turns it down by what the player gives up, from the want's own `decline`; the commission's stays "Turn it down".
const want = counterFrom(eelAfternoon as StateView).wants[0]!;
const wantWall = asFake(drawLedger(asDoc(new FakeDocument()), [], () => {}, [want]));
const button = wantWall.all().find((e) => e.dataset['action'] === 'note_decline')!;
assert.equal(button.text, 'Leave them unsalted');

// A want that lets a named person go without it words its button as the owed card does, from `who`.
const nanWall = asFake(drawLedger(asDoc(new FakeDocument()), [], () => {}, [{ ...want, decline: null, who: 'Nan' }]));
assert.equal(nanWall.all().find((e) => e.dataset['action'] === 'let_want_go')!.text, 'Let Nan go without it');
assert.equal(nanWall.all().filter((e) => e.dataset['action'] === 'note_decline').length, 0);
