// Every figure the page draws is labelled in words: an arrow, a unit or a bare number does not read aloud as the
// sentence it stands for, so each `.fig` carries a role and an aria-label that says it in full.
import assert from 'node:assert/strict';
import type { CommandResult, EndSlotPreviewView, HoldingView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { figure, figureEl, partsEl } from '../../src/counter/figure';
import { plaque } from '../../src/counter/scene';
import { drawWork, itemBlock } from '../../src/counter/talk/choices';
import { letGoLines } from '../../src/counter/time/letgo';
import { FakeDocument, FakeElement, asDoc, asFake } from '../dom';
import endNight from './fixtures/end_slot_preview_night_lapse.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const doc = asDoc(new FakeDocument());
const state = (wilfAfterNext as CommandResult).state;
const counter = counterFrom(state);
const eel = counter.visit!.trade!.holdings[0]!;
const owing: HoldingView = { ...counter.visit!.trade!.holdings[1]!, owed: [{ villager: { id: 'bryony', name: 'Bryony', portrait: null }, left_after: 0 }] };

/** The figures under `node`, each checked for a words-only label that is not just its drawn text. */
function labelled(node: FakeElement): FakeElement[] {
  const figs = node.all().filter((e) => e.className.split(' ').includes('fig'));
  for (const f of figs) {
    assert.equal(f.attrs['role'], 'img', `figure "${f.text}" has a role`);
    const say = f.attrs['aria-label'] ?? '';
    assert.ok(say !== '' && say !== f.text && !/[→−]/.test(say), `figure "${f.text}" is said in words, got "${say}"`);
  }
  return figs;
}

// The control: a figure drawn without its words is caught by the same check.
const bare = new FakeElement('div', new FakeDocument());
bare.append(asFake(figureEl(doc, figure('0 → 1', '0 → 1', 'Stock'))));
assert.throws(() => labelled(bare), 'an arrow said as an arrow fails');
const unlabelled = new FakeElement('div', new FakeDocument());
const raw = new FakeElement('span', new FakeDocument());
raw.className = 'fig';
unlabelled.append(raw);
assert.throws(() => labelled(unlabelled), 'a figure with no role or label fails');

const kinds = (node: FakeElement): string[] => labelled(node).map((f) => f.attrs['aria-label'] ?? '');

// Stock and its change, and a commission the trade would leave owed.
assert.deepEqual(kinds(asFake(itemBlock(doc, eel, null, eel.name))), ['Stock: 0, then 1']);
assert.deepEqual(kinds(asFake(itemBlock(doc, { ...eel, held_now: 2, held_after: 2 }, null, eel.name))), ['Stock: 2, unchanged']);
assert.deepEqual(kinds(asFake(itemBlock(doc, owing, null, owing.name))),
  [`Stock: 1, then 0`, `Bryony is owed ${owing.name}. Stock: 1, then 0`]);

// The hours a trade takes, and the hours the slot has left.
assert.deepEqual(kinds(asFake(drawWork(doc, counter.visit, true))).filter((s) => s.startsWith('Takes')), ['Takes 1 hour']);
assert.deepEqual(kinds(asFake(plaque(doc, counter))), [`${counter.slot.hoursLeft} hours left`]);

// The hours that go unspent when a slot ends.
const list = new FakeElement('ul', new FakeDocument());
list.append(...letGoLines(endNight as EndSlotPreviewView).flatMap((p) => partsEl(doc, [p])).map((n) => (typeof n === 'string' ? n : asFake(n as HTMLElement))));
assert.deepEqual(kinds(list), ['6 hours go unspent']);
