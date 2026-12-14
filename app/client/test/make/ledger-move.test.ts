// The wall note of a promise that lacks a unit offers to take the one set aside for another villager, and draws the cart
// lines the API composes; both are keyed on the API's fields (`move`, `cart_next`, `cart_missed`).
import assert from 'node:assert/strict';
import type { CommandResult, LineView, StateView } from '../../src/api';
import { labelOf } from '../../src/actions/vocabulary';
import { drawLedger, noteOf } from '../../src/counter/talk/ledger';
import { asDoc, asFake, FakeDocument } from '../dom';
import commissionDue from '../counter/fixtures/state_commission_due_today.json';
import orderedCart from '../source/fixtures/ordered_cart.json';

const base = (commissionDue as StateView).ledger[0]!;
const line = (text: string): LineView => ({ id: 'cart_line', speaker: { kind: 'shop', id: null, name: 'The shop' }, mood: 'neutral', spans: [{ text, points_at: [], cue: null }], figures: [] });
const move = { source: 'hob_sore_throat', villager: { id: 'hob', name: 'Hob Tanner', called: 'Hob', portrait: null }, remedy: { id: 'warm_ginger', name: 'Warm ginger' } };
const owed = { ...base, move };

const sent: [string, unknown][] = [];
const drawn = (entry: StateView['ledger'][number]) => asFake(drawLedger(asDoc(new FakeDocument()), [entry], (kind, payload) => { sent.push([kind, payload]); }));
const buttons = (entry: StateView['ledger'][number]) => drawn(entry).all().filter((e) => e.dataset['action'] === 'move_aside');

// The control is drawn when `move` is set and only then, labelled from the remedy's and the villager's names.
assert.equal(buttons(base).length, 0, 'no move, no control');
const [button] = buttons(owed);
assert.ok(button, 'move set: a control');
assert.equal(labelOf('move_aside', { remedy: 'Warm ginger', who: 'Hob' }), "Use Hob's warm ginger");
assert.equal(button.text.startsWith("Use Hob's warm ginger"), true, button.text);

// It sends the move for this promise's visit and the source the API names.
button.click();
assert.deepEqual(sent, [['move_aside', { visit: 'lettice_son_walks', source: 'hob_sore_throat' }]]);

// A unit on the shelf to set aside is the better offer: the two never share a note.
assert.equal(buttons({ ...owed, asidable: true }).length, 0);

// The cart lines draw whole, dated, from the fields.
const next = 'Needs ginger · Josiah\'s cart, Tuesday 24 February';
const missed = "Josiah's cart had ginger on Tuesday 24 February.";
const texts = (entry: StateView['ledger'][number]) => drawn(entry).all().filter((e) => e.className === 'needs').map((e) => e.text);
assert.deepEqual(texts(base), []);
const ingredient = { id: 'ginger', name: 'Ginger', icon: null };
const day = base.due;
assert.deepEqual(texts({ ...base, cart_next: { ingredient, day, line: line(next), last: null } }), [next]);
assert.deepEqual(texts({ ...base, cart_missed: { ingredient, day, line: line(missed), last: null } }), [missed]);
assert.equal(noteOf({ ...base, cart_next: { ingredient, day, line: line(next), last: null } }).cartNext, next);
// The only cart left in the window, today's or a later one, ends its line with the clause saying no other brings it.
const clause = 'No other cart brings it before this falls due.';
assert.equal(noteOf({ ...base, cart_next: { ingredient, day, line: line(next), last: line(clause) } }).cartNext, `${next} · ${clause}`);
assert.deepEqual(texts({ ...base, cart_next: { ingredient, day, line: line(next), last: line(clause) } }), [`${next} · ${clause}`]);

// An ingredient a dated cart line names gets that line alone: its generic where-line goes, keyed on the ingredient id. The
// other ingredients keep theirs, and a line for an ingredient the note does not lack replaces nothing.
const lacking = (orderedCart as CommandResult).state.ledger[0]!;
const valerian = lacking.needs[0]!;
const comfrey = { ...valerian, ingredient: { id: 'comfrey', name: 'Comfrey', icon: null } };
const dated = (id: string) => ({ ingredient: { ...valerian.ingredient, id }, day, line: line(`Needs ${id} · Josiah's cart, Friday 6 February`), last: null });
const needsOf = (entry: StateView['ledger'][number]) => drawn(entry).all().filter((e) => e.className === 'needs').map((e) => e.text);
const both = { ...lacking, needs: [valerian, comfrey] };
assert.deepEqual(needsOf({ ...lacking, cart_next: dated(valerian.ingredient.id) }), ["Needs valerian · Josiah's cart, Friday 6 February"]);
assert.deepEqual(needsOf({ ...both, cart_next: dated(valerian.ingredient.id) }),
  ["Needs comfrey · Ebba's herb bed, afternoons", "Needs valerian · Josiah's cart, Friday 6 February"]);
assert.deepEqual(needsOf({ ...lacking, cart_next: dated('comfrey') }),
  ["Needs valerian · Ebba's herb bed, afternoons", "Needs comfrey · Josiah's cart, Friday 6 February"]);
assert.deepEqual(needsOf(lacking), ["Needs valerian · Ebba's herb bed, afternoons"], 'no dated line: the generic line stays');
