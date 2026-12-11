// A done slot (#562): "Go on" is talk only. On the closing line it closes the slip and passes no time; the bar's End is
// live and the only control that ends the slot. While the step about the slot passing is up, End is the control it
// lights, and its tap passes that step as it ends the slot. From a captured done slot.
import assert from 'node:assert/strict';
import type { CommandResult } from '../../src/api';
import { counterFrom, type Counter } from '../../src/counter/facts';
import { drawCounter, type Actions } from '../../src/counter/scene';
import { talkFor } from '../../src/counter/talk/talk';
import { ACTIONS, type ActionId } from '../../src/actions/vocabulary';
import { END_DONE } from '../../src/intro/intro';
import slotDone from './fixtures/settled/slot_done.json';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

const counter = counterFrom((slotDone as CommandResult).state);
assert.ok(counter.slotDone && counter.closing !== null, 'a done slot with its closing line');

function room(shown: Counter, index: number) {
  const calls: string[] = [];
  const none = () => undefined;
  const actions = {
    openCalendar: none, openWindow: none, openShelves: none, openGrimoire: none, openMortar: none, openSupplies: none,
    toTitle: none, openBackRoom: none, advance: none, openCase: none, openWait: none, clearTalk: none, say: none,
    send: (kind: string) => { calls.push(`send:${kind}`); },
    endSlot: () => { calls.push('endSlot'); },
    letItGo: none,
    closeSlip: () => { calls.push('closeSlip'); },
    introduce: (intro: string, _line: string | null, then: () => void) => { calls.push(`introduce:${intro}`); then(); },
  } satisfies Actions;
  const talk = talkFor(null, [], shown.closing);
  const drawn = asFake(drawCounter(asDoc(new FakeDocument()), shown, { talk, index, message: null }, actions));
  const buttons = drawn.all().filter((e: FakeElement) => e.tag === 'button' && e.dataset['action'] !== undefined);
  const live = buttons.filter((b) => b.attrs['aria-disabled'] !== 'true');
  return { calls, live, slip: drawn.querySelector<FakeElement>('.slip'), end: live.find((b) => b.dataset['action'] === 'end_slot') };
}

// The closing line: its control is the plain Go on, and pressing it closes the slip without ending the slot.
const closing = room(counter, 0);
assert.equal(closing.slip?.dataset['line'], counter.closing?.id);
const goOn = closing.slip?.all().find((e: FakeElement) => e.dataset['action'] === 'go_on');
assert.ok(goOn !== undefined, 'the closing line has Go on');
goOn.click();
assert.deepEqual(closing.calls, ['closeSlip'], 'Go on closes the slip and sends nothing');
const passing = closing.live.filter((b) => (ACTIONS[b.dataset['action'] as ActionId] as { passes?: true }).passes === true);
assert.deepEqual(passing.map((b) => b.dataset['action']), ['end_slot'], 'End is the one live control that ends the slot');
assert.ok(!('go_on_slot' in ACTIONS), 'no Go on passes the slot');
assert.ok(closing.end !== undefined && !closing.end.classList.contains('target'), 'End is live and unlit with no step up');
closing.end.click();
assert.deepEqual(closing.calls, ['closeSlip', 'endSlot']);

// The slip closed: nothing left to press on it.
const closed = room(counter, 1);
assert.equal(closed.slip?.all().filter((e: FakeElement) => e.tag === 'button').length, 0, 'a closed slip has no button');

// The step about the slot passing lights End, and End passes it as the slot ends.
const step = { id: 'slot_passes', points_at: END_DONE, line: 'Press End.' };
const lit = room({ ...counter, introductions: { on: true, step, greyed: [], tidy: null } }, 0);
assert.ok(lit.end?.classList.contains('target'), 'End is lit by the step');
assert.equal(lit.live.filter((b) => b.classList.contains('target')).length, 1, 'nothing else is lit');
assert.equal(lit.slip?.all().find((e: FakeElement) => e.dataset['action'] === 'go_on')?.classList.contains('target'), false, 'Go on is not lit');
lit.end!.click();
assert.deepEqual(lit.calls, ['introduce:slot_passes', 'endSlot']);
