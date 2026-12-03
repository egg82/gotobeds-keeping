// A make the hours can't cover (#431), from the API's captured answers: day two's morning with the salt in and 1 h left,
// so the 2 h eels are refused. The mortar's card and the want's note each show "Takes 2 h" and "1 h left", and the card's
// Make stands down as End does (#413); with the hours there, both show only "Takes 2 h".
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { MakeSheet } from '../../src/counter/make/sheet';
import { drawLedger } from '../../src/counter/talk/ledger';
import type { StateStack } from '../../src/shell/stack';
import { asDoc, asDom, asFake, FakeDocument, type FakeElement } from '../dom';
import eelAfternoon from './fixtures/eel_afternoon.json';
import saltShort from './fixtures/salt_short.json';

const short = counterFrom(saltShort as StateView);
const ready = counterFrom(eelAfternoon as StateView);
const figures = (node: FakeElement): string[] => node.all().filter((e) => e.attrs['role'] === 'img').map((e) => e.attrs['aria-label'] ?? '');

function sheet(counter: typeof short): { layer: FakeElement; sent: string[] } {
  const doc = new FakeDocument();
  const layer = doc.createElement('div');
  const sent: string[] = [];
  new MakeSheet({} as StateStack, counter, (kind) => { sent.push(kind); }).enter(asDom(layer)); // the sheet only pops the stack on close
  return { layer, sent };
}
const cards = (layer: FakeElement): FakeElement[] => layer.all().filter((e) => e.tag === 'li' && e.className.startsWith('recipe'));
const makeOf = (card: FakeElement): FakeElement => card.querySelector<FakeElement>('[data-action="make"]')!;

const { layer, sent } = sheet(short);
const eel = cards(layer)[1]!;
assert.deepEqual(figures(eel), ['Takes 2 hours', '1 hour left']);
const make = makeOf(eel);
assert.deepEqual([make.dataset['stoodDown'], make.attrs['aria-disabled'], make.attrs['aria-label']],
  ['', 'true', 'Make salted eel: takes 2 hours, more than are left']);
assert.ok(make.className.includes('greyed'));
make.click();
assert.deepEqual(sent, [], 'a stood-down Make sends nothing');
assert.equal(make.ownerDocument.focused?.dataset['action'], 'close', 'its tap moves the focus to the way back');

const live = cards(sheet(ready).layer)[1]!;
assert.deepEqual(figures(live), ['Takes 2 hours'], 'with the hours there, no hours left beside it');
assert.deepEqual([makeOf(live).dataset['stoodDown'], makeOf(live).attrs['aria-disabled']], [undefined, undefined]);

const note = (counter: typeof short): FakeElement =>
  asFake(drawLedger(asDoc(new FakeDocument()), [], () => undefined, counter.wants, counter.day.number, counter.slot, counter.recipes.map((r) => r.id)));
assert.deepEqual(figures(note(short)), ['Takes 2 hours', '1 hour left'], 'the want says what the eels take and what is left');
assert.ok(!note(short).text.includes('You can salt'), 'and never that they can be salted now');
assert.equal(short.wants[0]?.under?.id, 'want_salt_short', 'the API gives the line for too little time');
assert.deepEqual(figures(note(ready)), ['Takes 2 hours'], 'a want the hours cover says what it takes, and no hours left');
assert.ok(note(ready).text.includes('You can salt the eels now.'));
