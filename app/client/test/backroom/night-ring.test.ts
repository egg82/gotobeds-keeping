// A slack ring the night's work lists (counter/fixtures/capture.py's night with Kit's ring slack): it waits on the table
// as a slip with the wall's Renew label and price, one tap opens its ring's screen, and the wall's bar offers no Renew of
// its own (docs/decisions/principles.md, "One action, one word, one place").
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { backRoomFrom, type RenewFacts } from '../../src/backroom/facts';
import { drawBackRoom, type RoomActions } from '../../src/backroom/scene';
import { counterFrom } from '../../src/counter/facts';
import nightJson from './fixtures/night_slack_kit.json';
import { FakeDocument, FakeElement, asDoc, asFake, tap } from '../dom';

const night = nightJson as StateView;

function room(view: StateView): { renewed: RenewFacts[]; drawn: FakeElement } {
  const renewed: RenewFacts[] = [];
  const noop = (): void => {};
  const actions: RoomActions = {
    openWork: noop, unthreadNow: noop, renew: (r) => renewed.push(r), letItGo: noop, stayUp: noop, openCalendar: noop,
    openWindow: noop, openGrimoire: noop, openJars: noop, endSlot: noop, toCounter: noop, introduce: (_i, _l, then) => then(),
  };
  return { renewed, drawn: asFake(drawBackRoom(asDoc(new FakeDocument()), counterFrom(view), backRoomFrom(view), [], actions)) };
}

{
  const [ring] = night.wall;
  assert.ok(ring?.renewal?.night_work === true && ring.renewal.workable, 'the API lists the slack ring with the night\'s work');
  const { renewed, drawn } = room(night);
  const slip = tap(drawn, '[data-action="renew_slip"]');
  assert.deepEqual(renewed.map((r) => r.ring), [ring.ring], 'one tap opens its ring\'s screen');
  assert.equal(slip.closest<FakeElement>('.slips')?.dataset['region'], 'surface', 'the slip waits on the table');
  assert.ok(slip.text.startsWith(`Renew: ${ring.name}`), 'with the wall\'s Renew label');
  assert.match(slip.text, /Takes/, 'and its price');
  assert.match(slip.text, /If it gives way, Kit starts growing again\./, 'and what comes back if it gives way');
  const held = room({ ...night, wall: night.wall.map((r) => ({ ...r, gives_way: null })) });
  assert.doesNotMatch(tap(held.drawn, '[data-action="renew_slip"]').text, /If it gives way/, 'a ring with no such line shows none');
  assert.equal(drawn.querySelector<FakeElement>('.renew-bar')?.querySelector('[data-action="renew"]'), null, 'the wall\'s bar offers no Renew of its own');
  assert.ok(!slip.classList.contains('chosen'), 'no slip is chosen before the ring is tapped');
  tap(drawn, '.pick');
  assert.ok(slip.classList.contains('chosen'), 'tapping the ring on the wall chooses its slip');
}

{
  const pastWeek = { ...night, wall: night.wall.map((r) => (r.renewal === null ? r : { ...r, renewal: { ...r.renewal, night_work: false } })) };
  const { drawn } = room(pastWeek);
  assert.equal(drawn.querySelector('[data-action="renew_slip"]'), null, 'a ring past the week has no slip');
  assert.ok(drawn.querySelector<FakeElement>('.renew-bar')?.querySelector('[data-action="renew"]') != null, 'and the wall\'s bar renews it');
}
