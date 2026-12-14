// An input the shop holds that an open promise needs is named on the mortar's card before the player commits (#1128): the
// server's `held_for`, drawn through the supplies sheet's words, one line per such input, under Uses.
import assert from 'node:assert/strict';
import type { HeldForView, RecipeView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { MakeSheet } from '../../src/counter/make/sheet';
import type { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, type FakeElement } from '../dom';
import teaAfternoon from './fixtures/tea_afternoon.json';

const counter = counterFrom(teaAfternoon as StateView);
const bottle = counter.recipes.find((r) => r.id === 'chestnut_bottle')!;
const input = bottle.inputs[0]!.ingredient;
const lettice = { id: 'lettice', name: 'Lettice Crane', called: 'Lettice', portrait: null };
const held: HeldForView = { item: { id: input.id, name: input.name, kind: 'ingredient' }, villager: lettice, work: 'forgetting', remedy: null };

function owedLines(recipe: RecipeView): string[] {
  const layer = new FakeDocument().createElement('div');
  new MakeSheet({} as StateStack, { ...counter, recipes: [recipe] }, () => undefined, null, {}).enter(asDom(layer));
  return (layer as FakeElement).all().filter((e) => e.className === 'owed').map((e) => e.text);
}

assert.deepEqual(owedLines({ ...bottle, held_for: [] }), [], 'nothing held for a promise: no line');
assert.deepEqual(owedLines({ ...bottle, held_for: [held] }), [`Lettice's forgetting needs the ${input.name.toLowerCase()}.`]);
