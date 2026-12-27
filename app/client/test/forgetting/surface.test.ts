// The back room's slip for a forgetting and the price of lighting it, from answers captured off the real API over the
// shipped content (fixtures/capture.py): the night Lettice's forgetting is owed, and the state after it is burnt.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { priceOf } from '../../src/forgetting/words';
import { figure } from '../../src/counter/figure';
import { said, shown } from '../figures';
import nightJson from './fixtures/forget_night.json';
import forgottenJson from './fixtures/forgotten.json';

const night = nightJson as StateView;
const forgotten = forgottenJson as CommandResult;
// The slip names the night and the fewest memories, and opens while the rules allow. Its words are the shipped case's,
// read from the night's listing.
const [slip] = backRoomFrom(night).forgettings;
const [work] = night.forget_work;
assert.ok(slip !== undefined && work !== undefined);
assert.deepEqual([slip.kind, slip.visit, slip.forgetting, slip.title, slip.workable, slip.blanks],
  ['forget', work.visit, work.forgetting, 'A forgetting', work.workable, work.blanks]);
assert.equal(slip.who, night.ledger.find((e) => e.visit === work.visit)?.villager.name);
assert.deepEqual(slip.price.slice(0, 2), ['Takes the night', figure(`${work.fewest} memory`, `Costs at least ${work.fewest} memory`, 'At least')]);
assert.deepEqual(backRoomFrom(forgotten.state).forgettings, [], 'burnt: the slip leaves the table');
assert.equal(forgotten.state.costs.memories_spent, night.costs.memories_spent + work.fewest);
const greyed = { ...night, forget_work: night.forget_work.map((w) => ({ ...w, workable: false, short_of_memories: true })) };
assert.deepEqual(backRoomFrom(greyed).forgettings.map((f) => [f.workable, f.short]),
  [[false, ['You have too few memories to give for it.']]], 'too few memories greys the slip, saying why');
assert.ok(slip.price.includes('Uses sage and bog myrtle') && slip.short.length === 0, 'the sage and bog myrtle the bundle binds are priced');
const noHerbs = { ...night, forget_work: night.forget_work.map((w) => ({ ...w, workable: false, needs: w.needs.map((n) => ({ ...n, short: 1 })) })) };
const [bare] = backRoomFrom(noHerbs).forgettings;
assert.deepEqual([bare?.price.includes('Uses sage'), bare?.short], [false, ["Needs sage and bog myrtle · Ebba's herb bed, from Monday"]],
  'a plant not held greys the slip, saying where it comes from');

assert.equal(shown(priceOf(1, ['Tea'])), '−1 memory · The label on Tea goes blank until you make it again');
assert.equal(shown(priceOf(2, ['Tea', 'Salve', 'Broth'])), '−2 memories · The labels on Tea and Salve go blank until you make them again');
assert.equal(shown(priceOf(3, ['Tea'])), '−3 memories · Have 1');
assert.equal(said(priceOf(3, ['Tea'])), 'Costs 3 memories. You have only 1 to give');
assert.equal(shown(priceOf(0, ['Tea'])), 'A memory of your own goes for each herb that burns');
