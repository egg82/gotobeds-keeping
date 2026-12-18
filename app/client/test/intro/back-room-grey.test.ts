// The Back room by day (#746, #1176): before its introduction a tap says the server's grey line only; after it, the door
// stands down as End does (inert, its name and its tap giving the reason); at night it opens the room; while a guided First
// runs it stays inert with no reason. From a captured counter, the slot and the greyed entry set here.
import assert from 'node:assert/strict';
import type { CommandResult } from '../../src/api';
import { counterFrom, type Counter } from '../../src/counter/facts';
import { drawCounter, type Actions } from '../../src/counter/scene';
import { backRoomByDayText } from '../../src/counter/talk/choices';
import { talkFor } from '../../src/counter/talk/talk';
import teaLabel from '../make/fixtures/tea_label.json';
import slotDone from '../counter/fixtures/settled/slot_done.json';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

const base = counterFrom((slotDone as CommandResult).state);
const grey = { id: 'back_room', points_at: 'to_back_room', line: 'Nothing waits in the back room yet.' };

interface Door { calls: string[]; said: string[]; inert: boolean; name: string | undefined }

function tapDoor(shown: Counter): Door {
  const calls: string[] = [];
  const said: string[] = [];
  const none = () => undefined;
  const actions = {
    openCalendar: none, openWindow: none, openShelves: none, openGrimoire: none, openMortar: none, openSupplies: none,
    toTitle: none, advance: none, openCase: none, openWait: none, clearTalk: none, send: none, endSlot: none,
    letItGo: none, closeSlip: none,
    say: (line: string) => { said.push(line); },
    openBackRoom: () => { calls.push('openBackRoom'); },
    introduce: (intro: string, line: string | null, then: () => void) => { calls.push(`introduce:${intro}:${line}`); then(); },
  } satisfies Actions;
  const talk = talkFor(shown.visit, [], shown.closing);
  const drawn = asFake(drawCounter(asDoc(new FakeDocument()), shown, { talk, index: Math.max(0, talk.items.length - 1), message: null }, actions));
  const door = drawn.all().find((e: FakeElement) => e.dataset['action'] === 'to_back_room');
  assert.ok(door !== undefined, 'the door is drawn');
  const inert = door.attrs['aria-disabled'] === 'true';
  const name = door.attrs['aria-label'];
  door.click();
  return { calls, said, inert, name };
}

const why = backRoomByDayText();
assert.equal(why, 'The back room is for the night, when there is work waiting.');
const intros = { on: true, step: null, greyed: [grey], tidy: null };
const introduced = { ...intros, greyed: [] };
const at = (id: string, i: typeof intros) => ({ ...base, slot: { ...base.slot, id }, introductions: i });

for (const id of ['morning', 'afternoon']) {
  const before = tapDoor(at(id, intros));
  assert.deepEqual(before.calls, [`introduce:back_room:${grey.line}`], `${id}, not yet introduced: the grey line, nothing opens`);
  assert.deepEqual(before.said, [], `${id}, not yet introduced: never both lines`);
  const after = tapDoor(at(id, introduced));
  assert.equal(after.inert, true, `${id}, introduced: the door is inert`);
  assert.ok(after.name?.endsWith(`, ${why}`), `${id}, introduced: its name gives the reason`);
  assert.deepEqual(after.said, [why], `${id}, introduced: a tap says the reason`);
  assert.deepEqual(after.calls, [], `${id}, introduced: nothing opens`);
}

const night = tapDoor(at('night', introduced));
assert.equal(night.inert, false, 'at night the door is live');
assert.deepEqual(night.calls, ['openBackRoom'], 'at night it opens the room');
assert.deepEqual(night.said, [], 'and says nothing');
assert.deepEqual(tapDoor(at('night', intros)).calls, [`introduce:back_room:${grey.line}`, 'openBackRoom'], 'at night the greyed tap says the line, then opens');

const first = counterFrom(teaLabel as CommandResult['state']);
assert.equal(first.visit?.guides_make, 'sleep_tea', 'the captured guided First has its make step up');
const guidedDay = tapDoor({ ...first, introductions: introduced });
assert.equal(guidedDay.inert, true, 'while a guided First runs the door stays inert');
assert.deepEqual(guidedDay.said, [], 'and gives no back-room reason');
assert.deepEqual(guidedDay.calls, [], 'and opens nothing');

for (const id of ['morning', 'afternoon', 'night']) {
  const fixed = tapDoor({ ...at(id, introduced), endingFixed: true });
  assert.deepEqual(fixed.said.length === 0 ? fixed.calls : fixed.said, id === 'night' ? ['openBackRoom'] : [why], `${id}, an ending fixed: the back room's line is unchanged`);
}
