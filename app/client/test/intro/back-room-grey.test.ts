// The greyed Back room by day (#746): its tap says the server's line and opens nothing; at night it opens the room. From a
// captured counter, the slot and the greyed entry set here.
import assert from 'node:assert/strict';
import type { CommandResult } from '../../src/api';
import { counterFrom, type Counter } from '../../src/counter/facts';
import { drawCounter, type Actions } from '../../src/counter/scene';
import { talkFor } from '../../src/counter/talk/talk';
import slotDone from '../counter/fixtures/settled/slot_done.json';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

const base = counterFrom((slotDone as CommandResult).state);
const grey = { id: 'back_room', points_at: 'to_back_room', line: 'Nothing waits in the back room yet.' };

function tapDoor(shown: Counter): string[] {
  const calls: string[] = [];
  const none = () => undefined;
  const actions = {
    openCalendar: none, openWindow: none, openShelves: none, openGrimoire: none, openMortar: none, openSupplies: none,
    toTitle: none, advance: none, openCase: none, openWait: none, clearTalk: none, say: none, send: none, endSlot: none,
    letItGo: none, closeSlip: none,
    openBackRoom: () => { calls.push('openBackRoom'); },
    introduce: (intro: string, line: string | null, then: () => void) => { calls.push(`introduce:${intro}:${line}`); then(); },
  } satisfies Actions;
  const drawn = asFake(drawCounter(asDoc(new FakeDocument()), shown, { talk: talkFor(null, [], shown.closing), index: 0, message: null }, actions));
  const door = drawn.all().find((e: FakeElement) => e.dataset['action'] === 'to_back_room');
  assert.ok(door !== undefined, 'the door is drawn');
  door.click();
  return calls;
}

const intros = { on: true, step: null, greyed: [grey], tidy: null };
const day = { ...base, slot: { ...base.slot, id: 'morning' }, introductions: intros };
assert.deepEqual(tapDoor(day), [`introduce:back_room:${grey.line}`], 'by day the greyed tap says the line and opens nothing');
assert.deepEqual(tapDoor({ ...day, introductions: { ...intros, greyed: [] } }), [], 'once introduced, the day tap is still inert');
const night = { ...base, slot: { ...base.slot, id: 'night' }, introductions: intros };
assert.deepEqual(tapDoor(night), [`introduce:back_room:${grey.line}`, 'openBackRoom'], 'at night the greyed tap says the line, then opens');
