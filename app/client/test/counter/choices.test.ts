// Which choices the beat at the counter offers, and when a trade offers no take; from real API output.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom, dayText } from '../../src/counter/facts';
import { choiceSpecs, goOnSpec, idleSpec, lookOffer } from '../../src/counter/talk/choices';
import { talkFor } from '../../src/counter/talk/talk';
import backMade from './fixtures/owing/made.json';
import backUnmade from './fixtures/owing/unmade.json';
import saltJar from '../make/fixtures/salt_jar_offers_wait.json';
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
assert.equal(bryony.visit?.guided, true);
assert.deepEqual(labels(diagnosis), [], 'the guided First offers only its case: no keeping it for later, no turning it down');
assert.deepEqual(lookOffer(bryony.visit!, () => undefined)?.lit, true, 'its case is the lit control');

// A diagnosis that is not the guided First: its case first, then keeping it for later, then turning it down; the two
// ways of letting go are quiet, and say plainly how they differ. The fields are turned on the captured visit.
const normal = { ...bryony.visit!, guided: false, declinable: true, deferrable: true };
const normalSpecs = choiceSpecs(normal);
assert.deepEqual(labels(normalSpecs), ['Keep it for later', 'Turn it down']);
assert.deepEqual(normalSpecs.map((s) => s.quiet), [true, true]);
assert.deepEqual(normalSpecs[0]?.command, { kind: 'next', payload: {} });
assert.deepEqual(normalSpecs[1]?.command, { kind: 'decline', payload: { visit: 'bryony_gran_tired' } });
const look = lookOffer(normal, () => undefined);
assert.equal(look?.label, 'Look into it');
assert.equal(look?.lit, undefined, 'only the guided First lights it');
assert.deepEqual(labels(choiceSpecs({ ...normal, declinable: false })), ['Keep it for later'], 'an offer the API says cannot be declined offers no decline');
assert.equal(lookOffer({ ...normal, kind: 'trade' }, () => undefined), null, 'only a diagnosis has a case to open');

const wilfState = (wilfAfterNext as CommandResult).state;
const wilf = counterFrom(wilfState);
const trade = choiceSpecs(wilf.visit!);
assert.equal(wilf.visit?.trade?.takeable, true);
assert.deepEqual(labels(trade), ['Take the trade', 'Let them go']);
assert.deepEqual(trade[0], { action: 'take_trade', fill: {}, label: 'Take the trade', command: { kind: 'trade', payload: { visit: 'wilf_eels' } } });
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
assert.deepEqual(labels(choiceSpecs(scene.visit!)), [], 'a scene with no decision offers none: it ends on the slip\'s Go on');
assert.deepEqual(goOnSpec(scene.visit)?.command, { kind: 'next', payload: {} });
assert.equal(goOnSpec(bryony.visit!), null, 'a beat with a decision has no Go on');

// Bryony back for the tea: what she is owed is the decision, named from the API's remedy; the same scene before the tea
// is made says so. Real captured states.
const made = counterFrom(backMade as StateView);
assert.deepEqual(labels(choiceSpecs(made.visit!)), ['Hand over the sleep tea'], 'day one is the guided hand-over: it is the only choice, lit');
assert.deepEqual(choiceSpecs(made.visit!)[0]?.command, { kind: 'hand_over', payload: { visit: 'bryony_gran_tired' } });
assert.equal(choiceSpecs(made.visit!)[0]?.primary, true);
assert.equal(choiceSpecs(made.visit!)[0]?.lit, true);
assert.equal(goOnSpec(made.visit), null, 'a scene that waits on a decision has no Go on');
const unguided = { ...made.visit!, owing: { ...made.visit!.owing!, leavable: true } };
assert.deepEqual(labels(choiceSpecs(unguided)), ['Hand over the sleep tea', 'Let Bryony go without it'], 'later hand-overs can be left');
assert.equal(choiceSpecs(unguided)[1]?.quiet, true);
assert.equal(choiceSpecs(unguided)[0]?.lit, undefined);
// Wilf's empty salt jar offers a wait for the carter: the wait is the first choice (drawn by drawChoices), letting him go
// is beside it, and the scene has no Go on while the wait stands.
const jar = counterFrom((saltJar as CommandResult).state);
assert.equal(jar.visit?.kind, 'scene');
assert.deepEqual(labels(choiceSpecs(jar.visit!, true)), ['Let Wilf go']);
assert.equal(choiceSpecs(jar.visit!, true)[0]?.quiet, true);
assert.equal(goOnSpec(jar.visit!, true), null);
assert.notEqual(goOnSpec(jar.visit!, false), null, 'with no wait offered it is a plain Go on');
const unmade = counterFrom(backUnmade as StateView);
assert.deepEqual(labels(choiceSpecs(unmade.visit!)), ['Say the sleep tea is not ready']);
assert.equal(goOnSpec(unmade.visit), null);

// The ledger note's day: weekday, date and month, no year and no countdown.
assert.equal(wilf.ledger.length, 1);
assert.equal(wilf.ledger[0]?.villager.name, 'Bryony Teale');
assert.equal(dayText(wilf.ledger[0]!.due), 'Saturday 14 February');
assert.equal(counterFrom((emptyCounter as CommandResult).state).visit, null);
assert.equal(counterFrom((emptyCounter as CommandResult).state).ledger.length, 1, 'the commission stays on the wall with the counter empty');

// Sitting in the front room: offered only with nobody at the counter, by the hours the API names, and what it says
// comes back as the shop's own line, read like any reply. The slot's last hour says it sits the slot out.
const idle = counterFrom((emptyCounter as CommandResult).state);
assert.deepEqual({ ...idle.idle, place: null }, { hours: 1, ends_slot: false, ends: null, place: null });
const sitOut = (): void => {};
const SAYS = { window: 'Watch the street for an hour', stove: 'Sit by the stove for an hour', door: 'Stand in the doorway for an hour',
  shop: 'Mind the shop for an hour' } as const;
const place = idle.idle!.place;
assert.deepEqual(idleSpec(idle.idle!, idle.slot.label, sitOut),
  { action: 'sit', fill: { hours: 1, place }, label: SAYS[place], command: { kind: 'wait', payload: { hours: 1 } } },
  'the label says what you do and where, from the place the API names');
for (const p of ['window', 'stove', 'door', 'shop'] as const) {
  assert.equal((idleSpec({ ...idle.idle!, place: p }, idle.slot.label, sitOut) as { label: string }).label, SAYS[p]);
}
const last = counterFrom((idleLastHour as CommandResult).state);
assert.equal(last.slot.hoursLeft, 1);
assert.equal(last.idle?.ends_slot, true);
assert.deepEqual(idleSpec(last.idle!, last.slot.label, sitOut), { action: 'sit_out', fill: { slot: 'Morning' }, label: 'Sit out the morning', open: sitOut },
  'the slot\'s last hour opens what ending it lets go, and sends nothing itself');
assert.equal(bryony.idle, null, 'nobody sits by the window while Bryony waits at the counter');
assert.equal(counterFrom(nightEmpty as StateView).idle, null, 'the back room at night offers no front-room wait');
const waited = idleWait as CommandResult;
assert.equal(waited.said.length, 1);
assert.equal(waited.said[0]?.speaker.kind, 'shop');
assert.equal(waited.state.hours_left, idle.slot.hoursLeft - 1, 'the hour is spent');
assert.equal(waited.state.counter, null);
assert.deepEqual(talkFor(null, waited.said.map((line) => ({ line, people: [] }))).items.map((i) => i.line.id), [waited.said[0]?.id]);
