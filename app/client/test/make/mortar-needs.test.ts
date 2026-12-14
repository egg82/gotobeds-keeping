// The Mortar card's needs line follows who the make is for (#965): the chosen promise's own cart line, with its last-cart clause
// when no other cart brings the good in time; the shelf, and no pick yet, say the generic source ("The carter, Tuesday and Friday
// afternoons"), since neither promises a day.
import assert from 'node:assert/strict';
import type { LineView, RecipeView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { MakeSheet } from '../../src/counter/make/sheet';
import type { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, type FakeElement } from '../dom';
import teaAfternoon from './fixtures/tea_afternoon.json';

const line = (text: string): LineView => ({ id: 'cart_line', speaker: { kind: 'shop', id: null, name: 'The shop' }, mood: 'neutral', spans: [{ text, points_at: [], cue: null }], figures: [] });
const counter = counterFrom(teaAfternoon as StateView);
const bottle = counter.recipes.find((r) => r.id === 'chestnut_bottle')!;
const spirits = bottle.missing.find((n) => n.ingredient.id === 'spirits')!.ingredient;
const day = (teaAfternoon as StateView).ledger[0]!.due;
const owedTo = (who: string, visit: string): RecipeView['owed_to'][number] => ({
  visit, villager: { id: visit, name: `${who} Teale`, called: who, portrait: null }, due: day, no_cart: [],
  cart_next: { ingredient: spirits, day, line: line("Needs spirits · Josiah's cart, this afternoon"), last: line('No other cart brings it before this falls due.') },
});
const owed: RecipeView = { ...bottle, owed_to: [owedTo('Ivy', 'ivy_visit'), { ...owedTo('Wilf', 'wilf_visit'), cart_next: null, no_cart: [{ ingredient: spirits, line: line('No cart brings spirits before this falls due.') }] }], preselected: null };

function needs(aside: Record<string, string | null>): string[] {
  const layer = new FakeDocument().createElement('div');
  new MakeSheet({} as StateStack, { ...counter, recipes: [owed] }, () => undefined, null, aside).enter(asDom(layer));
  return (layer as FakeElement).all().filter((e) => e.className === 'needs').map((e) => e.text);
}
const generic = ['Needs horse chestnuts · Traded by Wat', 'Needs spirits · The carter, Tuesday and Friday afternoons'];

assert.deepEqual(needs({}), generic, 'nobody picked yet: no promise to answer for');
assert.deepEqual(needs({ chestnut_bottle: null }), generic, 'the shelf promises no day');
assert.deepEqual(needs({ chestnut_bottle: 'ivy_visit' }),
  ['Needs horse chestnuts · Traded by Wat', "Needs spirits · Josiah's cart, this afternoon · No other cart brings it before this falls due."]);
assert.deepEqual(needs({ chestnut_bottle: 'wilf_visit' }), ['Needs horse chestnuts · Traded by Wat', 'No cart brings spirits before this falls due.']);
