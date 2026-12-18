// A card greyed because tomorrow morning is already spent says why, on the card, keyed on the server's refusal code and on
// what spent the morning (#974): never on any other code.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { nightWhy } from '../../src/backroom/why';
import { drawBackRoom, type RoomActions } from '../../src/backroom/scene';
import { counterFrom } from '../../src/counter/facts';
import oneTapJson from '../unthreading/fixtures/one_tap_night.json';
import nightJson from '../unthreading/fixtures/release_night.json';
import wat from './fixtures/night_at_wat.json';
import { FakeDocument, asDoc, asFake } from '../dom';

const UNTHREADING = "Not tonight. Unthreading has already cost tomorrow morning's sleep.";
const STAYING = "Not tonight. Staying up has already cost tomorrow morning's sleep.";

assert.equal(nightWhy('already_asleep', 'releasing', null), UNTHREADING);
assert.equal(nightWhy('already_asleep', 'stay_up', null), STAYING);
assert.equal(nightWhy('already_asleep', null, null), null);
for (const code of [null, 'too_few_memories']) assert.equal(nightWhy(code, 'stay_up', 'releasing'), null, `${code}`);

const noop = (): void => {};
const actions: RoomActions = {
  openWork: noop, unthreadNow: noop, renew: noop, letItGo: noop, stayUp: noop, openCalendar: noop,
  openWindow: noop, openGrimoire: noop, openJars: noop, endSlot: noop, toCounter: noop, introduce: (_i, _l, then) => then(),
};

function drawn(view: StateView): string {
  return asFake(drawBackRoom(asDoc(new FakeDocument()), counterFrom(view), backRoomFrom(view), [], actions)).text;
}

{
  const view = wat as StateView;
  assert.ok(view.stay_up !== null && !drawn(view).includes('Not tonight.'), 'nothing is said while the morning is unspent');
  const spent = { ...view, stay_up: { ...view.stay_up, workable: false, refused: 'already_asleep', spent_by: 'releasing' as const } };
  assert.ok(drawn(spent).includes(UNTHREADING), 'a stay-up greyed after a releasing says so');
}

{
  const view = nightJson as StateView;
  const slip = (spent_by: 'releasing' | 'stay_up'): StateView => ({
    ...view, release_work: view.release_work.map((w) => ({ ...w, workable: false, refused: 'already_asleep', spent_by })) });
  assert.ok(drawn(slip('stay_up')).includes(STAYING), 'a releasing slip greyed after a stay-up says so');
  assert.ok(drawn(slip('releasing')).includes(UNTHREADING));
  const tap = oneTapJson as StateView;
  const now: StateView = { ...tap, release_work: tap.release_work.map((w) => ({ ...w, workable: false, refused: 'already_asleep', spent_by: 'stay_up' as const })) };
  assert.ok(drawn(now).includes(STAYING), 'and so does a one-tap releasing');
}

// Before commit, each card says it rules the other out, keyed on the server's fields.
{
  const view = wat as StateView;
  const stay = (rules: boolean): string => drawn({ ...view, stay_up: { ...view.stay_up!, rules_out_releasing: rules } });
  assert.ok(stay(true).includes("+6 h · You'll sleep through tomorrow morning · No unthreading tonight after this"));
  assert.ok(!stay(false).includes('No unthreading'));
  const release = nightJson as StateView;
  const slip = (rules: boolean): string => drawn({ ...release, release_work: release.release_work.map((w) => ({ ...w, rules_out_stay_up: rules })) });
  assert.ok(slip(true).includes("You'll sleep through tomorrow morning · No staying up tonight after this"));
  assert.ok(!slip(false).includes('No staying up'));
}
