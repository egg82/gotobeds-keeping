// Making at the counter, from the API's captured answers (test/make/fixtures, written by the makepage capture script
// against the running api): what the mortar's sheet lists, what the stock readout says, and what a make comes to.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom, refusedName } from '../../src/counter/facts';
import commissionDueToday from '../counter/fixtures/state_commission_due_today.json';
import { heldOf, makePayload, rowOf, traysOf } from '../../src/counter/make/rows';
import { play } from '../../src/counter/talk/play';
import { personOf, talkFor } from '../../src/counter/talk/talk';
import bryonyState from '../counter/fixtures/bryony_state.json';
import eelAfternoon from './fixtures/eel_afternoon.json';
import madeKeptEel from './fixtures/made_kept_eel.json';
import madeTea from './fixtures/made_tea.json';
import teaAfternoon from './fixtures/tea_afternoon.json';
import { repliesOf } from '../../src/counter/talk/place';

const json = (body: unknown, status = 200): typeof fetch => async () => new Response(JSON.stringify(body), { status });

// The morning has nothing to make: the mortar has no recipes to list, so it stays inert.
assert.deepEqual(counterFrom(bryonyState as StateView).recipes, [], 'nothing is makeable in the morning');

// Day one's afternoon: the tea, from the one valerian, for its stated hour; Bryony is owed it, so the sheet asks who it
// is for and chooses her, the only one owed. The chestnut bottle follows, stood down for what the stock lacks.
const afternoon = counterFrom(teaAfternoon as StateView);
assert.deepEqual(afternoon.recipes.map((r) => [r.id, r.refused]), [['sleep_tea', null], ['chestnut_bottle', 'not_in_stock']]);
assert.deepEqual(afternoon.recipes.slice(0, 1).map((r) => rowOf(r, afternoon.slot)), [{
  makes: 'Sleep tea', uses: [{ name: 'Valerian', icon: 'valerian', text: 'Valerian' }], cost: [{ label: 'Takes', text: '2 h', say: 'Takes 2 hours' }],
  refused: null, held: [], needs: [], short: '', hours: 2, author: 'ebba', forgotten: false,
  command: { kind: 'make', payload: { recipe: 'sleep_tea' } },
  owedTo: [{ visit: 'bryony_gran_tired', who: 'Bryony', needs: [] }], preselected: 'bryony_gran_tired',
}]);
const row = rowOf(afternoon.recipes[0]!);
assert.deepEqual([makePayload(row, 'bryony_gran_tired'), makePayload(row, null)],
  [{ recipe: 'sleep_tea', aside: 'bryony_gran_tired' }, { recipe: 'sleep_tea' }], 'for her, or for the shelf');

// Day two's afternoon lists all three, in the API's order; the eel and salt each come once.
const day2 = counterFrom(eelAfternoon as StateView);
assert.deepEqual(day2.recipes.map((r) => rowOf(r).makes), ['Sleep tea', 'Salted eel', 'Bottled remedies for Coldhythe']);
assert.deepEqual(rowOf(day2.recipes[1]!).uses.map((u) => u.text), ['Eel', 'Salt']);
const twice = { ...day2.recipes[1]!, inputs: [{ ...day2.recipes[1]!.inputs[0]!, count: 2 }], hours: 3 };
assert.deepEqual([rowOf(twice).uses[0]?.text, rowOf(twice).cost], ['Eel ×2', [{ label: 'Takes', text: '3 h', say: 'Takes 3 hours' }]], 'more than one says how many');

// The stock readout says what the API holds, every item, with its count and icon.
assert.deepEqual(afternoon.stock.map(heldOf), [
  { id: 'bottled_stock', name: 'Bottled remedies for Coldhythe', icon: 'water', count: '×1', noMore: false, ebbaNotes: [] },
  { id: 'reed_salve', name: 'Salve for reed cuts', icon: 'honey', count: '×1', noMore: true, ebbaNotes: ["Bryony, for the cuts on her hands. She won't ask till they're bad, so don't let Wilf have the last of it."] },
  { id: 'valerian', name: 'Valerian', icon: 'valerian', count: '×1', noMore: false, ebbaNotes: [] },
]);
assert.equal(rowOf({ ...afternoon.recipes[0]!, author: 'you' }).author, 'you', 'a recipe in the shopkeeper\'s own hand says so');
assert.equal(heldOf({ ...afternoon.stock[0]!, icon: null }).icon, null, 'an item with no icon gets none');

// On the counter top the stock sits in trays by its kind field, the kinds in the order the API first lists them.
assert.deepEqual(traysOf(afternoon.stock).map((t) => [t.label, t.held.map((h) => h.id)]), [
  ['Remedies', ['bottled_stock', 'reed_salve']], ['Ingredients', ['valerian']],
]);
assert.deepEqual(traysOf([]), [], 'an empty shop has no trays');

// Making the tea: the body names the recipe and the log length the page saw; the counter is redrawn from what came back,
// nothing new said (so the reading the make found stays where it was), the hours spent, and the tea set aside for Bryony
// rather than put on the shelf.
const calls: string[] = [];
const recording: typeof fetch = async (input, init) => {
  calls.push(`${String(input)} ${String(init?.body)}`);
  return new Response(JSON.stringify(madeTea), { status: 200 });
};
const made = await play(afternoon, 'make', { recipe: 'sleep_tea', aside: 'bryony_gran_tired' }, recording);
assert.deepEqual(calls, [`/api/saves/${afternoon.saveId}/commands {"after":${afternoon.commands},"kind":"make","payload":{"recipe":"sleep_tea","aside":"bryony_gran_tired"}}`]);
assert.equal(made.kind, 'moved');
if (made.kind === 'moved') {
  assert.deepEqual((madeTea as CommandResult).said, []);
  assert.deepEqual(made.place, (madeTea as CommandResult).place);
  assert.equal(made.counter.slot.hoursLeft, afternoon.slot.hoursLeft - 2, 'the stated hours are the hours spent');
  assert.deepEqual(made.counter.stock.map((s) => s.id), ['bottled_stock', 'reed_salve'], 'made for her, it is set aside, not shelved');
  assert.deepEqual(made.counter.recipes.map((r) => [r.id, r.refused]), [['sleep_tea', 'not_in_stock']], 'no more valerian: the tea stands down');
  assert.equal(made.counter.ledger[0]?.set_aside, true);
}

// Salting the kept eel: nothing is made, the eel stays, and the shop's one line is read in the talk slot with no face.
const salted = await play(day2, 'make', { recipe: 'salt_eel' }, json(madeKeptEel));
assert.equal(salted.kind, 'moved');
if (salted.kind === 'moved') {
  assert.deepEqual(repliesOf(salted.place).map((r) => r.line.id), ['eel_salt_unchanged']);
  assert.equal(repliesOf(salted.place)[0]?.line.speaker.kind, 'shop');
  assert.equal((madeKeptEel as CommandResult).meets, null);
  const talk = talkFor(salted.counter.visit, repliesOf(salted.place));
  assert.deepEqual(talk.items.map((i) => i.line.id), ['eel_salt_unchanged'], 'the afternoon counter is empty: the line is all there is');
  assert.equal(personOf(talk.items[0]!), null, 'no face: Bryony waits on the wall, and the line is the shop\'s own');
  assert.equal(salted.counter.stock.find((s) => s.id === 'cold_eel')?.count, 1, 'the eel is as it was');
  assert.equal(salted.counter.stock.some((s) => s.id === 'salted_eel'), false);
}

// A make the rules refuse comes back as a shake, and the counter stays as drawn.
assert.deepEqual(await play(afternoon, 'make', { recipe: 'sleep_tea' }, json({ error: 'not_enough_hours' }, 422)), { kind: 'held', message: null });

// A make the stock refuses keeps its card, stood down, with a line per first source for what it lacks (#576): Fog syrup
// with neither angelica nor comfrey in, both from the herb bed, shares one line. From real API output.
const due = counterFrom(commissionDueToday as StateView);
const fog = rowOf(due.recipes.find((r) => r.id === 'fog_syrup')!, due.slot);
assert.deepEqual([fog.refused, fog.needs, fog.short, fog.cost.map((f) => f.say)],
  ['not_in_stock', ["Needs angelica and comfrey · Ebba's herb bed, afternoons"], 'angelica and comfrey', ['Takes 2 hours']]);
const bottle = rowOf(due.recipes.find((r) => r.id === 'chestnut_bottle')!, due.slot);
assert.deepEqual(bottle.needs, ['Needs horse chestnuts · Traded by Wat', 'Needs spirits · The carter, Tuesday and Friday afternoons']);
assert.equal(refusedName('Make fog syrup', fog.hours, 'not_in_stock', 'morning', fog.short), 'Make fog syrup: takes 2 hours, needs angelica and comfrey');
assert.equal(refusedName('Make tea', 2, 'not_enough_hours', 'morning', 'valerian'), 'Make tea: takes 2 hours, more than are left, needs valerian');
assert.equal(refusedName('Make tea', 2, 'slot_closed', 'night'), 'Make tea: takes 2 hours, the shop is shut tonight');
assert.equal(refusedName('Make tea', 2, 'slot_closed', 'afternoon', 'valerian'), 'Make tea: takes 2 hours, the shop is shut this afternoon, needs valerian');
assert.deepEqual(rowOf(due.recipes.find((r) => r.id === 'sleep_tea')!).needs, [], 'a make the stock covers says nothing of it');
