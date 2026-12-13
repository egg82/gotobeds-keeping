// A Make waiting on who it is for says so on its card ("Choose who it's for."), from the API's owed_to and preselected: with
// two owed and none chosen, until a pick; with one preselected, never; with the hours refusing it, not (the hours are why).
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { MakeSheet } from '../../src/counter/make/sheet';
import type { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, type FakeElement } from '../dom';
import teaAfternoon from './fixtures/tea_afternoon.json';

const ASK = "Choose who it's for.";
const base = teaAfternoon as unknown as StateView; // the capture's own shape -- the fixture's JSON types are narrower
const tea = base.recipes[0]!;
const other = { ...tea.owed_to[0]!, visit: 'nan_gran_tired' };

function card(recipe: Partial<typeof tea>): { make: FakeElement; li: FakeElement; text: string } {
  const doc = new FakeDocument();
  const layer = doc.createElement('div');
  const counter = counterFrom({ ...base, recipes: [{ ...tea, ...recipe }] });
  new MakeSheet({ kept: () => undefined } as unknown as StateStack, counter, () => undefined).enter(asDom(layer)); // a stack that only keeps -- the sheet pops nothing here
  const li = layer.all().find((e) => e.tag === 'li' && e.className.startsWith('recipe'))!;
  return { make: li.querySelector<FakeElement>('[data-action="make"]')!, li, text: li.text };
}

const asking = card({ owed_to: [tea.owed_to[0]!, other], preselected: null });
assert.equal(asking.make.disabled, true);
assert.ok(asking.text.includes(ASK), 'two owed and none chosen: the card says why Make is down');

asking.li.querySelector<FakeElement>('input')!.change();
assert.ok(!asking.li.text.includes(ASK), 'a pick takes the line away');
assert.equal(asking.make.disabled, false);

assert.ok(!card({}).text.includes(ASK), 'one owed and preselected: nothing to choose');
assert.ok(!card({ owed_to: [], preselected: null }).text.includes(ASK), 'nobody owed it: it goes to the shelf');
assert.ok(!card({ owed_to: [tea.owed_to[0]!, other], preselected: null, refused: 'not_enough_hours' }).text.includes(ASK), 'the hours refuse it: that is the reason shown');
