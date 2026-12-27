// A want the server says is held for an open promise (`held_for`) is named under its pay choice before the player picks
// it, a lot the server holds back from paying by itself (`held_back`) still opens its pay picker, and a card that cannot
// take anything says whose promise holds it.
import assert from 'node:assert/strict';
import type { HeldForView, SourcingView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { lotCard, PAY_PROMPT, PAY_SAME, payPrompt } from '../../src/counter/source/lot';
import { heldForText } from '../../src/counter/source/rows';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';
import cartAfternoon from './fixtures/cart_afternoon.json';

const lot = counterFrom(cartAfternoon as StateView).sourcing.find((s) => s.lot)!;
const myrtle = lot.pays.find((p) => p.id === 'bog_myrtle')!;
const sage = lot.pays.find((p) => p.id === 'sage')!;
const lettice = { id: 'lettice', name: 'Lettice Crane', called: 'Lettice', portrait: null };
const forgetting: HeldForView = { item: myrtle, villager: lettice, work: 'forgetting', remedy: null };
const linctus: HeldForView = { item: sage, villager: { id: 'nan', name: 'Nan Teale', called: 'Nan', portrait: null }, work: 'remedy',
  remedy: { id: 'linctus', name: 'Chest linctus', kind: 'remedy' } };

assert.equal(heldForText([]), null);
assert.equal(heldForText([forgetting]), "Lettice's forgetting needs it.");
assert.equal(heldForText([forgetting], 'Bog myrtle'), "Lettice's forgetting needs the bog myrtle.");
assert.equal(heldForText([forgetting, linctus]), "Lettice's forgetting and Nan's chest linctus need it.");
const tea: HeldForView = { item: { id: 'sleep_tea', name: 'Sleep tea', kind: 'remedy' }, villager: { id: 'bryony', name: 'Bryony Gran', called: 'Bryony', portrait: null }, work: 'waiting',
  remedy: { id: 'sleep_tea', name: 'Sleep tea', kind: 'remedy' } };
assert.equal(heldForText([tea]), 'Bryony Gran is waiting on it.');
assert.equal(heldForText([tea], 'Sleep tea'), 'Bryony Gran is waiting on the sleep tea.');
assert.equal(heldForText([forgetting, tea]), "Lettice's forgetting needs it. Bryony Gran is waiting on it.");

const held: SourcingView = { ...lot, takeable: false, held_back: true, held_for: [forgetting],
  pays: lot.pays.map((p) => ({ ...p, held: p.id === 'bog_myrtle' || p.id === 'sage' ? 1 : 0 })) };
const doc = asDoc(new FakeDocument());
const prompt = asFake(payPrompt(doc, held, () => {}));
const lines = prompt.querySelectorAll<FakeElement>('.choice').map((c) => c.querySelector<FakeElement>('.owed')?.text ?? null);
assert.deepEqual(lines, [null, "Lettice's forgetting needs it."], 'the sage carries no line; the myrtle names Lettice');

let bought = false;
const card = asFake(lotCard(doc, held, () => { bought = true; }));
const buy = card.querySelector<FakeElement>('button.make-go');
assert.ok(buy !== null && buy.attrs['aria-disabled'] === undefined, 'a held-back lot keeps a Buy the player can press, to name its payment');
const refused = asFake(lotCard(doc, { ...held, held_back: false }, () => { bought = true; }));
assert.equal(refused.querySelector<FakeElement>('button.make-go')?.attrs['aria-disabled'], 'true', 'a lot refused for anything else has no live Buy');
assert.equal(bought, false);

const says = ['.ask', '.same'].map((c) => prompt.querySelector<FakeElement>(c)?.text);
assert.deepEqual(says, [PAY_PROMPT, PAY_SAME], 'the prompt says the payments buy the same thing');
const alone = asFake(payPrompt(doc, { ...held, pays: held.pays.map((p) => ({ ...p, held: p.id === 'sage' ? 1 : 0 })) }, () => {}));
assert.equal(alone.querySelector<FakeElement>('.same'), null, 'and not when there is only one to give');
const uses = prompt.querySelectorAll<FakeElement>('.choice').map((c) => c.querySelector<FakeElement>('.used')?.text ?? null);
assert.ok(uses.length === 2 && uses.every((u) => u !== null && u !== ''), 'each herb says what it is used in, or that no known recipe takes it');
