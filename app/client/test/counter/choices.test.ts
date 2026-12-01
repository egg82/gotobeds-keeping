// Which choices the beat at the counter offers, and when a trade's button is dead; from real API output.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom, dayText } from '../../src/counter/facts';
import { canTrade, choiceSpecs } from '../../src/counter/talk/choices';
import bryonyState from './fixtures/bryony_state.json';
import emptyCounter from './fixtures/empty_counter.json';
import josiah from './fixtures/josiah_day_two.json';
import walkScene from './fixtures/walk_scene.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const labels = (specs: { label: string }[]): string[] => specs.map((s) => s.label);

const bryony = counterFrom(bryonyState as StateView);
const diagnosis = choiceSpecs(bryony, bryony.visit!);
assert.deepEqual(labels(diagnosis), ['Not now'], 'a diagnosis can be put off; its case opens from the slot beside the choices');
assert.deepEqual(diagnosis[0]?.command, { kind: 'next', payload: {} });

const wilfState = (wilfAfterNext as CommandResult).state;
const wilf = counterFrom(wilfState);
const trade = choiceSpecs(wilf, wilf.visit!);
assert.deepEqual(labels(trade), ['Take the trade', 'Let them go']);
assert.deepEqual(trade[0], { label: 'Take the trade', dead: false, command: { kind: 'trade', payload: { visit: 'wilf_eels' } } });
assert.deepEqual(trade[1]?.command, { kind: 'next', payload: {} }, 'letting a trade go is next');
assert.equal(wilf.visit?.trade?.hours, 1);

// The take button is dead exactly when the slot cannot pay the hours the card shows, whichever rule says so.
const poor = counterFrom({ ...wilfState, hours_left: 0 });
assert.equal(canTrade(poor, poor.visit!), false, 'no hours left');
assert.equal(choiceSpecs(poor, poor.visit!)[0]?.dead, true);
assert.equal(choiceSpecs(poor, poor.visit!)[1]?.dead, false, 'letting go costs nothing and always works');
const shut = counterFrom({ ...wilfState, slot_closed: true, hours_left: 4 });
assert.equal(canTrade(shut, shut.visit!), false, 'a closed slot has no hours to spend');
const exact = counterFrom({ ...wilfState, hours_left: wilf.visit?.trade?.hours ?? 99 });
assert.equal(canTrade(exact, exact.visit!), true, 'exactly enough hours is enough');

const day2 = counterFrom((josiah as CommandResult).state);
assert.equal(day2.visit?.who[0]?.id, 'josiah');
assert.deepEqual(choiceSpecs(day2, day2.visit!)[0]?.command.payload, { visit: 'josiah_cart' });

const scene = counterFrom(walkScene as StateView);
assert.deepEqual(labels(choiceSpecs(scene, scene.visit!)), ['Continue']);

// The ledger note's day: weekday, date and month, no year and no countdown.
assert.equal(wilf.ledger.length, 1);
assert.equal(wilf.ledger[0]?.villager.name, 'Bryony Teale');
assert.equal(dayText(wilf.ledger[0]!.due), 'Saturday 14 February');
assert.equal(counterFrom((emptyCounter as CommandResult).state).visit, null);
assert.equal(counterFrom((emptyCounter as CommandResult).state).ledger.length, 1, 'the commission stays on the wall with the counter empty');
