// While the squeeze stands (#965), the wall note's line for its ingredient ends with the API's line ("· Wilf needs it
// too"): the dated cart line when it names that ingredient, else the ingredient's own needs line. Keyed on `squeeze`.
import assert from 'node:assert/strict';
import type { CommandResult, LineView, StateView } from '../../src/api';
import { drawLedger } from '../../src/counter/talk/ledger';
import { asDoc, asFake, FakeDocument } from '../dom';
import orderedCart from '../source/fixtures/ordered_cart.json';

type Entry = StateView['ledger'][number];
const line = (text: string): LineView => ({ id: 'cart_line', speaker: { kind: 'shop', id: null, name: 'The shop' }, mood: 'neutral', spans: [{ text, points_at: [], cue: null }], figures: [] });
const lacking = (orderedCart as CommandResult).state.ledger[0]!;
const valerian = lacking.needs[0]!;
const comfrey = { ...valerian, ingredient: { id: 'comfrey', name: 'Comfrey', icon: null } };
const squeeze = (id: string) => ({ ingredient: { ...valerian.ingredient, id }, villager: { id: 'wilf', name: 'Wilf Fenn', called: 'Wilf', portrait: null }, line: line("Wilf needs it too") });
const needsOf = (entry: Entry) => asFake(drawLedger(asDoc(new FakeDocument()), [entry], () => {})).all().filter((e) => e.className === 'needs').map((e) => e.text);

assert.deepEqual(needsOf({ ...lacking, squeeze: null }), ["Needs valerian · Ebba's herb bed, afternoons"], 'no squeeze, no ending');
assert.deepEqual(needsOf({ ...lacking, squeeze: squeeze(valerian.ingredient.id) }), ["Needs valerian · Ebba's herb bed, afternoons · Wilf needs it too"]);
// Its ingredient gets a line of its own, so the ending names only it.
assert.deepEqual(needsOf({ ...lacking, needs: [valerian, comfrey], squeeze: squeeze('comfrey') }),
  ["Needs valerian · Ebba's herb bed, afternoons", "Needs comfrey · Ebba's herb bed, afternoons · Wilf needs it too"]);
// On the dated cart line when that names it.
const dated = { ingredient: valerian.ingredient, day: lacking.due, line: line("Needs valerian · Josiah's cart, Tuesday 10 March"), last: null };
assert.deepEqual(needsOf({ ...lacking, cart_next: dated, squeeze: squeeze(valerian.ingredient.id) }),
  ["Needs valerian · Josiah's cart, Tuesday 10 March · Wilf needs it too"]);
// The stock holds it, but not enough for both: the uses line carries it.
assert.deepEqual(needsOf({ ...lacking, needs: [{ ...valerian, short: 0 }], squeeze: squeeze(valerian.ingredient.id) }), ["Uses valerian · Wilf needs it too"]);
// Once no cart is left (`no_cart`), the API's line replaces that ingredient's needs line; the others keep theirs.
const none = { ingredient: valerian.ingredient, line: line('No cart brings valerian before this falls due.') };
assert.deepEqual(needsOf({ ...lacking, needs: [valerian, comfrey], squeeze: null, no_cart: [none] }),
  ["Needs comfrey · Ebba's herb bed, afternoons", 'No cart brings valerian before this falls due.']);
assert.deepEqual(needsOf({ ...lacking, squeeze: null, no_cart: [] }), ["Needs valerian · Ebba's herb bed, afternoons"], 'a cart left, no line');
