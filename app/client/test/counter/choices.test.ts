// Which choices the beat at the counter offers, and when a trade offers no take; from real API output.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom, dayText } from '../../src/counter/facts';
import { choiceSpecs, idleSpec } from '../../src/counter/talk/choices';
import { talkFor } from '../../src/counter/talk/talk';
import bryonyState from './fixtures/bryony_state.json';
import emptyCounter from './fixtures/empty_counter.json';
import idleWait from './fixtures/idle/wait_result.json';
import idleLastHour from './fixtures/idle/last_hour.json';
import nightEmpty from './fixtures/night_empty_counter.json';
import josiah from './fixtures/josiah_day_two.json';
import walkScene from './fixtures/walk_scene.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const labels = (specs: { label: string }[]): string[] => specs.map((s) => s.label);

const bryony = counterFrom(bryonyState as StateView);
const diagnosis = choiceSpecs(bryony.visit!);
assert.deepEqual(labels(diagnosis), ['Not now', 'Turn it down'], 'a diagnosis can be put off or turned down; its case opens from the slot beside the choices');
assert.deepEqual(diagnosis[0]?.command, { kind: 'next', payload: {} });
assert.deepEqual(diagnosis[1]?.command, { kind: 'decline', payload: { visit: 'bryony_gran_tired' } });
const undeclinable = { ...bryony.visit!, declinable: false };
assert.deepEqual(labels(choiceSpecs(undeclinable)), ['Not now'], 'an offer the API says cannot be declined offers no decline');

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

// Sitting in the front room: offered only with nobody at the counter, by the hours the API names, and what it says
// comes back as the shop's own line, read like any reply. The slot's last hour says it sits the slot out.
const idle = counterFrom((emptyCounter as CommandResult).state);
assert.deepEqual(idle.idle, { hours: 1, ends_slot: false, ends: null });
const sitOut = (): void => {};
assert.deepEqual(idleSpec(idle.idle!, idle.slot.label, sitOut), { label: 'Sit an hour', command: { kind: 'wait', payload: { hours: 1 } } });
const last = counterFrom((idleLastHour as CommandResult).state);
assert.equal(last.slot.hoursLeft, 1);
assert.equal(last.idle?.ends_slot, true);
assert.deepEqual(idleSpec(last.idle!, last.slot.label, sitOut), { label: 'Sit out the morning', open: sitOut },
  'the slot\'s last hour opens what ending it lets go, and sends nothing itself');
assert.equal(bryony.idle, null, 'nobody sits by the window while Bryony waits at the counter');
assert.equal(counterFrom(nightEmpty as StateView).idle, null, 'the back room at night offers no front-room wait');
const waited = idleWait as CommandResult;
assert.equal(waited.said.length, 1);
assert.equal(waited.said[0]?.speaker.kind, 'shop');
assert.equal(waited.state.hours_left, idle.slot.hoursLeft - 1, 'the hour is spent');
assert.equal(waited.state.counter, null);
assert.deepEqual(talkFor(null, waited.said.map((line) => ({ line, people: [] }))).items.map((i) => i.line.id), [waited.said[0]?.id]);
