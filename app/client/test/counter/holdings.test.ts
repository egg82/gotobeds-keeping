// What a trade card says about stock and use, from the captured API answer for Wilf's eel trade and the fields turned.
import assert from 'node:assert/strict';
import type { CommandResult, HoldingView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { ebbaNoteText, holdsFigure, labelText, NO_MORE_TEXT, owedFigures, usedText } from '../../src/counter/talk/holdings';
import { itemBlock } from '../../src/counter/talk/choices';
import { drawStock } from '../../src/counter/make/stock';
import { FakeDocument, asDoc, asFake } from '../dom';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const trade = counterFrom((wilfAfterNext as CommandResult).state).visit!.trade!;
const [eel, salve] = trade.holdings;
assert.deepEqual(trade.holdings.map((h) => h.id), ['cold_eel', 'reed_salve'], 'offers first, then wants');

assert.deepEqual(holdsFigure(eel!), { label: 'Stock', text: '0 → 1', say: 'Stock: 0, then 1' });
assert.deepEqual(holdsFigure(salve!), { label: 'Stock', text: '1 → 0', say: 'Stock: 1, then 0' });
assert.equal(usedText(eel!), 'Not in any recipe you know yet', 'no known recipe takes the eel on day one (#1100)');
assert.equal(usedText(salve!), null, 'a counter remedy has no use line');

const known: HoldingView = { ...eel!, used_in: [{ id: 'salted_eel', name: 'Salted eel' }, { id: 'sleep_tea', name: 'Sleep tea' }] };
assert.equal(usedText(known), 'Used in: Salted eel, Sleep tea');
assert.deepEqual(holdsFigure({ ...eel!, held_now: 2, held_after: 2 }), { label: 'Stock', text: '2', say: 'Stock: 2, unchanged' }, 'a trade that cannot be taken changes nothing');

assert.equal(labelText(salve!), "Ebba's label: For reed cuts on the hands.");
assert.equal(labelText(eel!), null, 'an ingredient has no label');
assert.deepEqual(owedFigures(salve!), [], 'the captured trade owes nothing');
const owing: HoldingView = { ...salve!, owed: [{ villager: { id: 'bryony', name: 'Bryony', called: 'Bryony', portrait: null }, left_after: 0 }] };
assert.deepEqual(owedFigures(owing), [{ who: 'Bryony',
  figure: { label: 'Owed', text: '1 → 0', say: 'Bryony is owed Salve for reed cuts. Stock: 1, then 0' } }]);

// A remedy nothing makes or brings in again says so under its stock, on the trade card and on the shelf; the server's field decides.
const doc = asDoc(new FakeDocument());
const SAID = "You can't make more of this. Once it's gone, it's gone.";
assert.equal(NO_MORE_TEXT, SAID);
assert.equal(salve!.no_more, true, 'the captured salve has no way back');
assert.equal(eel!.no_more, false, 'an ingredient never says it');
assert.ok(asFake(itemBlock(doc, salve, null, salve!.name)).text.includes(SAID), 'the trade card says it');
assert.ok(!asFake(itemBlock(doc, { ...salve!, no_more: false }, null, salve!.name)).text.includes(SAID), 'a remedy that can be restocked does not');
assert.ok(!asFake(itemBlock(doc, eel, null, eel!.name)).text.includes(SAID));
const stock = [{ id: 'reed_salve', kind: 'remedy', name: 'Salve for reed cuts', icon: 'honey', count: 1, no_more: true, ebba_notes: [] as string[] },
  { id: 'sleep_tea', kind: 'remedy', name: 'Sleep tea', icon: 'kettle', count: 2, no_more: false, ebba_notes: [] as string[] }] as const;
const shelf = asFake(drawStock(doc, [...stock]));
assert.equal(shelf.all().filter((e) => e.text === SAID).length, 1, 'only the remedy with no way back says it on the shelf');

// Ebba's note about that remedy rides under the line, quoted as hers, on the card and on the shelf: the server's `ebba_notes`
// decide, and a remedy that can be restocked draws none.
const NOTE = "Bryony, for the cuts on her hands. She won't ask till they're bad, so don't let Wilf have the last of it.";
assert.deepEqual(salve!.ebba_notes, [NOTE], 'the captured salve carries the note');
assert.deepEqual(eel!.ebba_notes, [], 'an ingredient carries none');
assert.equal(ebbaNoteText(NOTE), `Ebba's note: “${NOTE}”`);
const card = asFake(itemBlock(doc, salve, null, salve!.name)).all().map((e) => e.text);
assert.ok(card.includes(ebbaNoteText(NOTE)), 'the trade card draws the note');
assert.ok(card.indexOf(ebbaNoteText(NOTE)) > card.indexOf(SAID), 'under the no-more line');
assert.ok(!asFake(itemBlock(doc, { ...salve!, no_more: false }, null, salve!.name)).text.includes('Ebba\'s note'), 'no note on a remedy that can be restocked');
const noted = asFake(drawStock(doc, [{ ...stock[0], ebba_notes: [NOTE] }, { ...stock[1], ebba_notes: [] }]));
assert.equal(noted.all().filter((e) => e.text === ebbaNoteText(NOTE)).length, 1, 'the shelf draws it once, under the salve');
