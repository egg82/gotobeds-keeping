// Every back-room card a working has greyed says why, on the card (#974): each refusal code the room shows, with each
// working that can have taken the night, over every kind of card drawn at once. The kinds of working are read from the
// contract, so a working added there with no line fails here.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { nightWhy } from '../../src/backroom/why';
import { drawBackRoom, type RoomActions } from '../../src/backroom/scene';
import { counterFrom } from '../../src/counter/facts';
import spec from '../../generated/openapi.json';
import calls from '../bottle/fixtures/call_night.json';
import forgets from '../forgetting/fixtures/forget_night.json';
import oneTap from '../unthreading/fixtures/one_tap_night.json';
import releases from '../unthreading/fixtures/release_night.json';
import wat from './fixtures/night_at_wat.json';
import { FakeDocument, asDoc, asFake } from '../dom';

const noop = (): void => {};
const actions: RoomActions = {
  openWork: noop, unthreadNow: noop, renew: noop, letItGo: noop, stayUp: noop, openCalendar: noop,
  openWindow: noop, openGrimoire: noop, openJars: noop, endSlot: noop, toCounter: noop, introduce: (_i, _l, then) => then(),
};

type Taker = NonNullable<StateView['night_taken_by']>;
const takers = spec.components.schemas.StateView.properties.night_taken_by.anyOf[0]?.enum as Taker[];
assert.ok(takers.length >= 4, 'the contract names the workings that can take a night');

/** One night with a threading, a releasing, a one-tap releasing, a calling back, a forgetting and Stay up on it. */
const night = (): StateView => {
  const base = wat as StateView;
  const tap = (oneTap as StateView).release_work;
  return { ...base, release_work: [...(releases as StateView).release_work, ...tap], call_work: (calls as StateView).call_work,
    forget_work: (forgets as StateView).forget_work };
};

function cards(view: StateView): number {
  return view.night_work.length + view.release_work.length + view.call_work.length + view.forget_work.length + (view.stay_up === null ? 0 : 1);
}

function drawn(view: StateView): string {
  return asFake(drawBackRoom(asDoc(new FakeDocument()), counterFrom(view), backRoomFrom(view), [], actions)).text;
}

function greyed(view: StateView, refused: string, spent_by: 'releasing' | 'stay_up' | null, took: StateView['night_taken_by']): StateView {
  const dim = { workable: false, refused, spent_by };
  return { ...view, night_taken_by: took,
    night_work: view.night_work.map((w) => ({ ...w, ...dim })),
    release_work: view.release_work.map((w) => ({ ...w, ...dim })),
    call_work: view.call_work.map((w) => ({ ...w, ...dim })),
    forget_work: view.forget_work.map((w) => ({ ...w, ...dim })),
    stay_up: view.stay_up === null ? null : { ...view.stay_up, ...dim } };
}

const view = night();
const count = cards(view);
assert.ok(view.night_work.length > 0 && view.release_work.length > 1 && view.call_work.length > 0 && view.forget_work.length > 0 && view.stay_up !== null);
const readable = (line: string | null): string => {
  assert.ok(line !== null);
  return line;
};
const said = (text: string, line: string): number => text.split(line).length - 1;

for (const took of takers) {
  const line = readable(nightWhy('not_enough_hours', null, took));
  assert.equal(said(drawn(greyed(view, 'not_enough_hours', null, took)), line), count, `after ${took}, every card says: ${line}`);
}
assert.equal(said(drawn(greyed(view, 'not_enough_hours', null, null)), readable(nightWhy('not_enough_hours', null, null))), count);
for (const spent of ['releasing', 'stay_up'] as const) {
  const line = readable(nightWhy('already_asleep', spent, null));
  // Only a releasing or Stay up is ever refused `already_asleep`: a working that takes the night is refused for its hours.
  assert.equal(said(drawn(greyed(view, 'already_asleep', spent, 'forgetting')), line), view.release_work.length + 1, `after ${spent}, a releasing and Stay up say: ${line}`);
}
assert.equal(said(drawn(greyed(view, 'slot_closed', null, null)), readable(nightWhy('slot_closed', null, null))), count);
assert.equal(new Set(takers.map((t) => nightWhy('not_enough_hours', null, t))).size, takers.length, 'each working has a line of its own');
assert.equal(nightWhy('not_enough_hours', null, 'keeping'), 'Not tonight. Tying a keeping has already taken the night.');
assert.equal(nightWhy('not_enough_hours', null, null), "Not tonight. There isn't enough of the night left.");
assert.equal(nightWhy('too_few_memories', null, null), null, 'the forgetting says its own line for want of memories');
