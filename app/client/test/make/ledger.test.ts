// What a ledger note says and offers, and what a hand-over comes to, from the API's captured answers.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { noteOf } from '../../src/counter/talk/ledger';
import { play } from '../../src/counter/talk/play';
import { personOf, talkFor } from '../../src/counter/talk/talk';
import wilfAfterNext from '../counter/fixtures/wilf_after_next.json';
import promised from '../diagnosis/fixtures/serve_promised.json';
import handedOver from './fixtures/handed_over.json';
import madeTea from './fixtures/made_tea.json';
import teaAfternoon from './fixtures/tea_afternoon.json';

// Put off undiagnosed: the villager and the date, nothing owed and nothing to hand over; it can still be turned down.
const putOff = noteOf((wilfAfterNext as CommandResult).state.ledger[0]!);
assert.deepEqual(putOff, { visit: 'bryony_gran_tired', who: 'Bryony Teale', owes: null, due: 'By Saturday 14 February', hand: null,
  decline: { kind: 'decline', payload: { visit: 'bryony_gran_tired' } }, asked: null, terms: [] });

// Diagnosed, the tea not made yet: what is owed and nothing else.
const owed = noteOf((promised as CommandResult).state.ledger[0]!);
assert.deepEqual([owed.owes, owed.hand], ['Sleep tea owed', null]);
assert.deepEqual(noteOf((teaAfternoon as StateView).ledger[0]!).hand, null, 'still nothing to hand over before the tea is made');

// Made: one tap hands it over, free, naming the visit.
const ready = noteOf((madeTea as CommandResult).state.ledger[0]!);
assert.deepEqual(ready, {
  visit: 'bryony_gran_tired', who: 'Bryony Teale', owes: 'Sleep tea owed', due: 'By Saturday 14 February',
  hand: { kind: 'hand_over', payload: { visit: 'bryony_gran_tired' } }, decline: null, asked: null, terms: [],
});

// Handing over from the wall while Ebba's label (a scene with nobody in it) is at the counter: the hours stay, the note
// comes down, the tea leaves stock, and Bryony's reply is read first in the talk slot with her face, found on the ledger
// the command was sent from.
const before = counterFrom((madeTea as CommandResult).state);
assert.deepEqual([before.visit?.beat, before.visit?.who], ['sleep_tea_label', []]);
const step = await play(before, ready.hand!.kind, ready.hand!.payload, async () => new Response(JSON.stringify(handedOver)));
assert.equal(step.kind, 'moved');
if (step.kind === 'moved') {
  assert.equal(step.counter.slot.hoursLeft, before.slot.hoursLeft, 'a hand-over is free');
  assert.deepEqual(step.counter.ledger, []);
  assert.equal(step.counter.stock.some((s) => s.id === 'sleep_tea'), false);
  const talk = talkFor(step.counter.visit, step.replies);
  assert.deepEqual(talk.items.map((i) => i.line.id), ['bryony_takes_sleep_tea', 'sleep_tea_label', 'sleep_tea_recipe']);
  assert.equal(personOf(talk.items[0]!)?.id, 'bryony');
}

// A keeping that owes more nights says how many are left on its note, from the `nights` field.
const keeping = { ...(promised as CommandResult).state.ledger[0]!, owes: null, works: 'gran', nights: 2 };
assert.equal(noteOf(keeping).owes, 'Keeping owed, 2 nights left');
