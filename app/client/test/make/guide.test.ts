// Making's guided First and the salt jar's wait for the cart, from the API's captured answers.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { makeGuide } from '../../src/counter/make/guide';
import { waitLabel } from '../../src/actions/vocabulary';
import bryonyState from '../counter/fixtures/bryony_state.json';
import afterWilf from '../counter/fixtures/settled/after_wilf.json';
import madeTea from './fixtures/made_tea.json';
import teaLabel from './fixtures/tea_label.json';

// Ebba's label is at the counter and the tea can be made: the guide runs once her lines are read, never before.
const afternoon = counterFrom(teaLabel as StateView);
assert.equal(afternoon.visit?.guides_make, 'sleep_tea');
assert.equal(makeGuide(afternoon, false), null, 'the lines are read first');
const guide = makeGuide(afternoon, true);
assert.equal(guide?.recipe, 'sleep_tea');
assert.ok(guide !== null && guide.open.do !== '' && guide.open.why !== '' && guide.make.do !== '' && guide.make.why !== '');

// Made: the recipe is no longer listed, so the guide has ended, though the label is still at the counter.
const made = counterFrom((madeTea as CommandResult).state);
assert.equal(made.visit?.guides_make, 'sleep_tea');
assert.equal(makeGuide(made, true), null);
assert.equal(makeGuide(counterFrom(bryonyState as StateView), true), null, 'a beat that guides nothing has no guide');
assert.equal(makeGuide({ ...afternoon, visit: { ...afternoon.visit!, guides_make: 'no_script' } }, true), null,
  'a recipe with no script is made unguided');

// Once Wilf has gone the settled counter offers the wait for the cart, with the API's preview of what passes.
const jar = counterFrom((afterWilf as CommandResult).state);
assert.equal(jar.visit, null);
assert.deepEqual([jar.offeredWait?.id, jar.offeredWait?.preview.arrives.weekday], ['carter', 'tuesday']);
assert.equal(waitLabel(jar.offeredWait!.name), 'Wait for the carter');
assert.equal(waitLabel('Cobb'), 'Wait for Cobb');
assert.equal(counterFrom(bryonyState as StateView).offeredWait, null);
