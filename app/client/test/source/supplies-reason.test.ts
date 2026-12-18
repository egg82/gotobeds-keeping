// The Supplies basket stands down outside the afternoon with its reason (#1176), as End does: inert, its name ending with the
// reason, a tap saying it. Live whenever something comes now, in any slot; with an ending fixed (nothing comes, in any slot) it
// says nothing, as the line would be untrue; a guided make step or no counter leaves it inert with no line.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom, type Counter } from '../../src/counter/facts';
import { drawCounter, type Actions } from '../../src/counter/scene';
import { suppliesByDayText } from '../../src/counter/talk/choices';
import { talkFor } from '../../src/counter/talk/talk';
import teaAfternoon from './fixtures/tended_bed.json';
import teaLabel from '../make/fixtures/tea_label.json';
import forager from '../ask/fixtures/keep_gran_ask.json';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

interface Basket { opened: boolean; said: string[]; inert: boolean; name: string | undefined }

function tapBasket(shown: Counter | null): Basket {
  const said: string[] = [];
  let opened = false;
  const none = () => undefined;
  const actions = {
    openCalendar: none, openWindow: none, openShelves: none, openGrimoire: none, openMortar: none, openBackRoom: none,
    toTitle: none, advance: none, openCase: none, openWait: none, clearTalk: none, send: none, endSlot: none,
    letItGo: none, closeSlip: none, introduce: (_i: string, _l: string | null, then: () => void) => then(),
    say: (line: string) => { said.push(line); },
    openSupplies: () => { opened = true; },
  } satisfies Actions;
  const talk = talkFor(shown?.visit ?? null, [], shown?.closing ?? null);
  const drawn = asFake(drawCounter(asDoc(new FakeDocument()), shown, { talk, index: Math.max(0, talk.items.length - 1), message: null }, actions));
  const basket = drawn.all().find((e: FakeElement) => e.dataset['action'] === 'open_supplies');
  assert.ok(basket !== undefined, 'the basket is drawn');
  const inert = basket.attrs['aria-disabled'] === 'true';
  const name = basket.attrs['aria-label'];
  basket.click();
  return { opened, said, inert, name };
}

const why = suppliesByDayText();
assert.equal(why, 'Supplies are brought in the afternoon.');
const bed = counterFrom((teaAfternoon as CommandResult).state);
assert.equal(bed.slot.id, 'afternoon');
assert.ok(bed.sourcing.length > 0, 'the afternoon fixture has the herb bed');
const at = (id: string, sourcing = bed.sourcing, endingFixed = false): Counter => ({ ...bed, visit: null, slot: { ...bed.slot, id }, sourcing, endingFixed });

for (const id of ['morning', 'night']) {
  const shut = tapBasket(at(id, []));
  assert.equal(shut.inert, true, `${id}: inert`);
  assert.ok(shut.name?.endsWith(`, ${why}`), `${id}: its name gives the reason`);
  assert.deepEqual(shut.said, [why], `${id}: a tap says it`);
  assert.equal(shut.opened, false, `${id}: nothing opens`);
}

const afternoon = tapBasket(at('afternoon'));
assert.equal(afternoon.inert, false, 'afternoon with sourcing: live');
assert.deepEqual(afternoon.said, [], 'and says nothing');

for (const id of ['morning', 'afternoon', 'night']) {
  const fixed = tapBasket(at(id, [], true));
  assert.equal(fixed.inert, true, `${id}, an ending fixed: inert`);
  assert.deepEqual(fixed.said, [], `${id}: and says nothing, the line would be untrue`);
  assert.equal(fixed.name, undefined, `${id}: with no reason in its name`);
  assert.equal(fixed.opened, false, `${id}: nothing opens`);
}

const morningForager = counterFrom(forager as StateView);
assert.equal(morningForager.slot.id, 'morning');
assert.ok(morningForager.sourcing.length > 0, 'a forager at the counter in the morning');
const lit = tapBasket(morningForager);
assert.equal(lit.inert, false, 'a forager in the morning makes it live');
assert.deepEqual(lit.said, [], 'with no reason');

const first = counterFrom(teaLabel as StateView);
assert.equal(first.visit?.guides_make, 'sleep_tea');
const guided = tapBasket({ ...first, slot: { ...first.slot, id: 'morning' }, sourcing: [] });
assert.equal(guided.inert, true, 'a guided make step: inert');
assert.deepEqual(guided.said, [], 'with no line');

const none = tapBasket(null);
assert.equal(none.inert, true, 'no counter: inert');
assert.deepEqual(none.said, [], 'with no line');
