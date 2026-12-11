// A guided First's visit holds the day (#817): while it is at the counter the bar's End is drawn inert, its name saying why,
// and the choices carry the same line; End is live again once the visit is gone. From the captured day-one state.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { drawCounter, type Actions } from '../../src/counter/scene';
import { heldText } from '../../src/counter/talk/choices';
import { talkFor } from '../../src/counter/talk/talk';
import bryonyState from './fixtures/bryony_state.json';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

const none = () => undefined;
const actions = {
  openCalendar: none, openWindow: none, openShelves: none, openGrimoire: none, openMortar: none, openSupplies: none,
  toTitle: none, openBackRoom: none, advance: none, openCase: none, openWait: none, clearTalk: none, say: none, send: none,
  endSlot: none, letItGo: none, closeSlip: none, introduce: (_i: string, _l: string | null, then: () => void) => then(),
} as unknown as Actions;

function drawn(counter: ReturnType<typeof counterFrom>) {
  const talk = talkFor(counter.visit, [], null);
  const room = asFake(drawCounter(asDoc(new FakeDocument()), counter, { talk, index: talk.items.length - 1, message: null }, actions));
  return { room, end: room.all().find((e: FakeElement) => e.tag === 'button' && e.dataset['action'] === 'end_slot') };
}

const counter = counterFrom(bryonyState as StateView);
assert.equal(counter.visit?.guided, true, 'the captured state has her guided visit at the counter');
const why = heldText(counter.visit!);
assert.equal(why, "Bryony's case comes first. Settle it before you move on.");

const held = drawn(counter);
assert.equal(held.end?.attrs['aria-disabled'], 'true', 'End is inert while the guided visit is at the counter');
assert.ok(held.end?.attrs['aria-label']?.endsWith(`, ${why}`), 'its name says why');
assert.ok(held.room.all().some((e: FakeElement) => e.className.split(' ').includes('guided-held') && e.text === why), 'the choices say why');

const free = drawn({ ...counter, visit: { ...counter.visit!, guided: false } });
assert.notEqual(free.end?.attrs['aria-disabled'], 'true', 'an unguided visit leaves End live');
assert.ok(!free.room.all().some((e: FakeElement) => e.className.split(' ').includes('guided-held')), 'and says nothing');
