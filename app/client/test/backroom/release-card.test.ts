// What a releasing's card, the screen or board it opens, the line under the ring and the one action say, from nights
// captured over the shipped content (unthreading/fixtures/capture.py): the page draws the words the API sends, so a card
// and what it opens name the same thing. Maud's keeping is let out in parts; Gran's is undone whole.
import assert from 'node:assert/strict';
import type { StateView, UnthreadingView } from '../../src/api';
import { backRoomFrom, type ReleaseFacts } from '../../src/backroom/facts';
import { releaseScreen, RingSheet } from '../../src/backroom/ring-sheet';
import { drawBackRoom, type RoomActions } from '../../src/backroom/scene';
import { counterFrom } from '../../src/counter/facts';
import { StateStack } from '../../src/shell/stack';
import { UnthreadingState } from '../../src/unthreading/state';
import nightsJson from '../unthreading/fixtures/release_night.json';
import nightsTableJson from '../unthreading/fixtures/maud_nights.json';
import granJson from '../unthreading/fixtures/one_tap_night.json';
import yearsJson from '../unthreading/fixtures/maud_years_night.json';
import yesterdayJson from '../unthreading/fixtures/maud_yesterday_night.json';
import { FakeDocument, FakeElement, asDoc, asDom, asFake, stubObserver } from '../dom';

stubObserver();

const noop = (): void => {};
const actions: RoomActions = {
  openWork: noop, unthreadNow: noop, renew: noop, letItGo: noop, stayUp: noop, openCalendar: noop,
  openWindow: noop, openGrimoire: noop, openJars: noop, endSlot: noop, toCounter: noop, introduce: (_i, _l, then) => then(),
};

/** The text of the one drawn element `sel` finds, or null. */
const said = (drawn: FakeElement, sel: string): string | null => drawn.querySelector<FakeElement>(sel)?.text ?? null;

/** The first releasing of `view`, and the label its card in the room draws. */
function card(view: StateView, sel: string): { work: ReleaseFacts; label: string | null } {
  const [work] = backRoomFrom(view).releases;
  assert.ok(work !== undefined);
  const drawn = asFake(drawBackRoom(asDoc(new FakeDocument()), counterFrom(view), backRoomFrom(view), [], actions));
  return { work, label: (drawn.querySelector<FakeElement>(sel)?.kids[0] as FakeElement | undefined)?.text ?? null };
}

/** The card's button, then the heading, line and action of the one-tap screen it opens. */
function oneTap(view: StateView): (string | null)[] {
  const { work, label } = card(view, '.unthread-now');
  const root = new FakeElement('main', new FakeDocument());
  const stack = new StateStack(asDom(root));
  stack.push(new RingSheet(stack, releaseScreen(backRoomFrom(view), work, null), noop));
  const layer = root.kids[0] as FakeElement;
  return [label, said(layer, '.sheet-title'), said(layer, '.ring-line'), said(layer, '[data-action="unthread_sheet"]')];
}

const LET_OUT = "You let the cord out. You don't take it down.";
assert.deepEqual(oneTap(yesterdayJson as StateView), ["Let out one of Maud's days", "One of Maud's days", LET_OUT, 'Let it out']);
assert.deepEqual(oneTap(yearsJson as StateView), ["Let out Maud's years", "Maud's years", LET_OUT, 'Let it out']);
assert.deepEqual(oneTap(granJson as StateView),
  ["Unthread Gran's keeping", "Gran's keeping", "There's only the one way to take this cord down.", 'Unthread it']);

{
  const { work, label } = card(nightsJson as StateView, '.work-slip');
  const root = new FakeElement('main', new FakeDocument());
  const stack = new StateStack(asDom(root));
  stack.push(new UnthreadingState(stack, { saveId: 1, commands: 0, job: work, table: nightsTableJson as UnthreadingView }, noop));
  const layer = root.kids[0] as FakeElement;
  assert.deepEqual([label, said(layer, '.title'), said(layer, '[data-action="unthread"]')],
    ["Release Maud's nights", "Maud's nights", 'Unthread it'], 'the board heads with the part it lets out and keeps its own action');
}
