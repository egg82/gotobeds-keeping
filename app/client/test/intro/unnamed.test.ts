// Until the counter shows, the room behind the opening is drawn with no facts: on the naming page and through the
// opening's lines (the counter takes the named state only as the opening closes, `CounterState.named`). Every control that
// needs a save is inert there, the calendar among them, so nothing in the bar is lit but Menu. The calendar was live
// there, and with the bar's other controls dimmed it looked like a lit introduction (seen on the live site).
import assert from 'node:assert/strict';
import { drawCounter, type Actions } from '../../src/counter/scene';
import { talkFor } from '../../src/counter/talk/talk';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

const none = () => undefined;
const actions = {
  openCalendar: none, openWindow: none, openShelves: none, openGrimoire: none, openMortar: none, openSupplies: none,
  endSlot: none, letItGo: none, toTitle: none, openBackRoom: none, advance: none, send: none, openCase: none,
  openWait: none, introduce: none, clearTalk: none, closeSlip: none, say: none,
} satisfies Actions;

const room = asFake(drawCounter(asDoc(new FakeDocument()), null, { talk: talkFor(null, []), index: 0, message: null }, actions));
const bar = room.all().filter((e: FakeElement) => e.tag === 'button' && e.dataset['action'] !== undefined && e.parent?.className.includes('shelf'));
assert.ok(bar.length > 0, 'the bar was drawn');
const live = bar.filter((b) => b.attrs['aria-disabled'] !== 'true').map((b) => b.dataset['action']);
assert.deepEqual(live, ['menu'], 'with no save yet only Menu is live');
