// Every figure the page draws is labelled in words: an arrow, a unit or a bare number does not read aloud as the
// sentence it stands for, so each `.fig` carries a role and an aria-label that says it in full.
import assert from 'node:assert/strict';
import type { CommandResult, EndSlotPreviewView, HoldingView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { figure, figureEl, partsEl } from '../../src/counter/figure';
import { plaque } from '../../src/counter/scene';
import { drawWork, itemBlock } from '../../src/counter/talk/choices';
import { drawLedger, offeredMakes } from '../../src/counter/talk/ledger';
import { letGoLines } from '../../src/counter/time/letgo';
import { readFileSync } from 'node:fs';
import { FakeDocument, FakeElement, asDoc, asFake } from '../dom';
import customerHere from './fixtures/customer/at_counter.json';
import endNight from './fixtures/end_slot_preview_night_lapse.json';
import eelAfternoon from '../make/fixtures/eel_afternoon.json';
import carterCame from './fixtures/wait_for_carter_result.json';
import saltShort from '../make/fixtures/salt_short.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const doc = asDoc(new FakeDocument());
const state = (wilfAfterNext as CommandResult).state;
const counter = counterFrom(state);
const eel = counter.visit!.trade!.holdings[0]!;
const owing: HoldingView = { ...counter.visit!.trade!.holdings[1]!, owed: [{ villager: { id: 'bryony', name: 'Bryony', called: 'Bryony', portrait: null }, left_after: 0 }] };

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
list.append(...letGoLines(endNight as EndSlotPreviewView, counter.slot).flatMap((p) => partsEl(doc, [p])).map((n) => (typeof n === 'string' ? n : asFake(n as HTMLElement))));
assert.deepEqual(kinds(list), ['6 hours go unspent']);

// A want whose make the mortar offers says what it takes, as a serve does ("Takes 1 h"), and the hours left when they
// refuse it; one whose make is not offered (the morning the carter is waited for, his salt still to come) says neither.
const wall = (c: ReturnType<typeof counterFrom>): FakeElement =>
  asFake(drawLedger(doc, [], () => undefined, c.wants, c.day.number, c.slot, offeredMakes(c.recipes)));
assert.deepEqual(kinds(wall(counterFrom(eelAfternoon as StateView))), ['Takes 2 hours']);
assert.deepEqual(kinds(wall(counterFrom(saltShort as StateView))), ['Takes 2 hours', '1 hour left']);
const waiting = counterFrom((carterCame as CommandResult).state);
assert.deepEqual([waiting.wants.length, offeredMakes(waiting.recipes), kinds(wall(waiting))], [1, ['sleep_tea'], []],
  'a want whose make is not offered shows no cost, though another make is');
// The control: a note with an offered make drawn as if nothing were offered has no cost, and the check catches it.
const costless = asFake(drawLedger(doc, [], () => undefined, counterFrom(eelAfternoon as StateView).wants, 2, null, []));
assert.throws(() => assert.deepEqual(kinds(costless), ['Takes 2 hours']), 'an offered make with no cost on its note fails');

// One cost style (#350): the want note's cost and the customer card's cost each sit in a `.cost`, and one rule styles
// every `.cost` the page draws, so the two cannot drift apart.
const styled = (node: FakeElement): boolean => labelled(node).filter((f) => (f.attrs['aria-label'] ?? '').startsWith('Takes'))
  .every((f) => f.closest('.cost') !== null) && labelled(node).length > 0;
const here = counterFrom(customerHere as StateView);
assert.ok(styled(asFake(drawWork(doc, here.visit, true, here.slot))), 'the customer card draws its cost in .cost');
assert.ok(styled(wall(counterFrom(eelAfternoon as StateView))), 'the want note draws its cost in .cost');
const rule = readFileSync('src/counter/talk/talk.css', 'utf8').split('\n').find((l) => l.includes('.note .cost')) ?? '';
assert.ok(['.trade-card .cost', '.recipe .cost', '.note .cost'].every((s) => rule.includes(s)) && rule.includes('{'), 'one rule styles them all');
// The control: a note whose cost is drawn as the note's plain date line (`.due`) fails the same check.
const plain = new FakeElement('li', new FakeDocument());
plain.append(asFake(partsEl(doc, [figure('2 h', 'Takes 2 hours', 'Takes')])[0] as HTMLElement));
plain.className = 'note';
assert.equal(styled(plain), false, 'a note cost outside .cost fails');
