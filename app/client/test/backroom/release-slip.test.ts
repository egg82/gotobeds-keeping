// A releasing in the back room, from the releasing fixture's night (unthreading/fixtures/capture.py): the guided First's
// slip on the table opens its surface; a releasing the API lists as `one_tap` has no slip, and one tap in the choices
// row opens its ring's screen, with the slip's price and note, and no releasing surface opens.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { backRoomFrom, type ReleaseFacts } from '../../src/backroom/facts';
import { drawBackRoom, type RoomActions } from '../../src/backroom/scene';
import { counterFrom } from '../../src/counter/facts';
import nightJson from '../unthreading/fixtures/release_night.json';
import { FakeDocument, FakeElement, asDoc, asFake, tap } from '../dom';

const night = nightJson as StateView;

function room(view: StateView, sel: string): { opened: string[]; now: ReleaseFacts[]; hit: FakeElement; drawn: FakeElement } {
  const opened: string[] = [];
  const now: ReleaseFacts[] = [];
  const noop = (): void => {};
  const actions: RoomActions = {
    openWork: (w) => opened.push(w.visit), unthreadNow: (w) => now.push(w), renew: noop, stayUp: noop, openCalendar: noop,
    openWindow: noop, openGrimoire: noop, openJars: noop, endSlot: noop, toCounter: noop, introduce: (_i, _l, then) => then(),
  };
  const drawn = asFake(drawBackRoom(asDoc(new FakeDocument()), counterFrom(view), backRoomFrom(view), [], actions));
  return { opened, now, hit: tap(drawn, sel), drawn };
}

{
  const { opened, now, hit, drawn } = room(night, '.work-slip');
  assert.deepEqual([opened, now.length, hit.dataset['action']], [['v_pat'], 0, 'open_work'], 'the First opens its surface');
  assert.equal(drawn.querySelector('.unthread-now'), null);
}

{
  const work = night.release_work.map((w) => ({ ...w, one_tap: true }));
  const { opened, now, hit, drawn } = room({ ...night, release_work: work }, '.unthread-now');
  assert.deepEqual([opened, now.map((w) => w.visit)], [[], ['v_pat']], 'one tap opens its ring: no releasing surface opens');
  assert.equal(hit.dataset['action'], 'unthread_now');
  assert.equal(hit.closest<FakeElement>('[data-region="choices"]')?.dataset['region'], 'choices');
  assert.match(hit.text, /^Unthread R/, 'the control says what the tap does');
  assert.match(hit.text, /Takes the night.*You'll sleep through tomorrow morning.*Reg comes back/, 'and what it costs, as the slip did');
  assert.equal(drawn.querySelector('.work-slip'), null, 'and no slip waits on the table');
}
