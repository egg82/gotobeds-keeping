// Which choices the beat at the counter offers, and when a trade offers no take; from real API output.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom, dayText } from '../../src/counter/facts';
import { choiceSpecs } from '../../src/counter/talk/choices';
import bryonyState from './fixtures/bryony_state.json';
import emptyCounter from './fixtures/empty_counter.json';
import josiah from './fixtures/josiah_day_two.json';
import walkScene from './fixtures/walk_scene.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const labels = (specs: { label: string }[]): string[] => specs.map((s) => s.label);

const bryony = counterFrom(bryonyState as StateView);
const diagnosis = choiceSpecs(bryony.visit!);
assert.deepEqual(labels(diagnosis), ['Not now'], 'a diagnosis can be put off; its case opens from the slot beside the choices');
assert.deepEqual(diagnosis[0]?.command, { kind: 'next', payload: {} });

const wilfState = (wilfAfterNext as CommandResult).state;
const wilf = counterFrom(wilfState);
const trade = choiceSpecs(wilf.visit!);
assert.equal(wilf.visit?.trade?.takeable, true);
assert.deepEqual(labels(trade), ['Take the trade', 'Let them go']);
assert.deepEqual(trade[0], { label: 'Take the trade', command: { kind: 'trade', payload: { visit: 'wilf_eels' } } });
assert.deepEqual(trade[1]?.command, { kind: 'next', payload: {} }, 'letting a trade go is next');
assert.equal(wilf.visit?.trade?.hours, 1);

// A trade the API says the shop cannot take now (no hours, or nothing to pay with) offers only letting it go: the take is
// not drawn at all, whatever the slot's hours say. The captured trade with its one field turned.
const untakeable = { ...wilf.visit!, trade: { ...wilf.visit!.trade!, takeable: false } };
assert.deepEqual(choiceSpecs(untakeable).map((s) => s.command), [{ kind: 'next', payload: {} }]);
assert.deepEqual(labels(choiceSpecs(untakeable)), ['Let them go']);
const tight = counterFrom({ ...wilfState, hours_left: 0 });
assert.deepEqual(labels(choiceSpecs(tight.visit!)), ['Take the trade', 'Let them go'], 'the page trusts takeable, not its own reading of the hours');

const day2 = counterFrom((josiah as CommandResult).state);
assert.equal(day2.visit?.who[0]?.id, 'josiah');
assert.deepEqual(choiceSpecs(day2.visit!)[0]?.command.payload, { visit: 'josiah_cart' });

const scene = counterFrom(walkScene as StateView);
assert.deepEqual(labels(choiceSpecs(scene.visit!)), ['Continue']);

// The ledger note's day: weekday, date and month, no year and no countdown.
assert.equal(wilf.ledger.length, 1);
assert.equal(wilf.ledger[0]?.villager.name, 'Bryony Teale');
assert.equal(dayText(wilf.ledger[0]!.due), 'Saturday 14 February');
assert.equal(counterFrom((emptyCounter as CommandResult).state).visit, null);
assert.equal(counterFrom((emptyCounter as CommandResult).state).ledger.length, 1, 'the commission stays on the wall with the counter empty');
