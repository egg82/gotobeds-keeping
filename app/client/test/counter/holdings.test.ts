// What a trade card says about stock and use, from the captured API answer for Wilf's eel trade and the fields turned.
import assert from 'node:assert/strict';
import type { CommandResult, HoldingView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { holdsText, labelText, owedTexts, usedText } from '../../src/counter/talk/holdings';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const trade = counterFrom((wilfAfterNext as CommandResult).state).visit!.trade!;
const [eel, salve] = trade.holdings;
assert.deepEqual(trade.holdings.map((h) => h.id), ['cold_eel', 'reed_salve'], 'offers first, then wants');

assert.equal(holdsText(eel!), 'Holds 0 now, 1 after');
assert.equal(holdsText(salve!), 'Holds 1 now, 0 after');
assert.equal(usedText(eel!), 'Not used in anything you know yet', 'no known remedy uses the eel on day one');
assert.equal(usedText(salve!), null, 'a counter remedy has no use line');

const known: HoldingView = { ...eel!, used_in: [{ id: 'salted_eel', name: 'Salted eel' }, { id: 'sleep_tea', name: 'Sleep tea' }] };
assert.equal(usedText(known), 'Used in: Salted eel, Sleep tea');
assert.equal(holdsText({ ...eel!, held_now: 2, held_after: 2 }), 'Holds 2, unchanged', 'a trade that cannot be taken changes nothing');

assert.equal(labelText(salve!), "Ebba's label: For reed cuts on the hands.");
assert.equal(labelText(eel!), null, 'an ingredient has no label');
assert.deepEqual(owedTexts(salve!), [], 'the captured trade owes nothing');
const owing: HoldingView = { ...salve!, owed: [{ villager: { id: 'bryony', name: 'Bryony', portrait: null }, left_after: 0 }] };
assert.equal(owedTexts(owing).join(), "Bryony's Salve for reed cuts is owed: 0 left after");
