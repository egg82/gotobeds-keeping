// No step shows while a beat's person is on the slip (design ruling on #413): on day 2's morning, the exit line of the
// customer after Josiah keeps the waiting step off the screen and its control unlit, and offers "Go on", which
// clears the slip; then the step shows.
import assert from 'node:assert/strict';
import type { CommandResult } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { talkFor } from '../../src/counter/talk/talk';
import { drawParts, type Hands } from '../../src/counter/talk/visitor';
import { quietNow } from '../../src/intro/intro';
import traded from './fixtures/customers_gone.json';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

const result = traded as CommandResult;
const counter = counterFrom(result.state);
assert.equal(counter.visit, null);
assert.notEqual(counter.introductions.step, null, 'a step is waiting, so the test can fail');

const replies = result.said.map((line) => ({ line, people: [] }));
let cleared = 0;
const hands = {
  advance: () => undefined, send: () => undefined, openCase: () => undefined, closePage: () => undefined,
  openWait: () => undefined, endSlot: () => undefined, introduce: () => undefined, clearTalk: () => { cleared += 1; },
} satisfies Hands;

function parts(withReplies: boolean) {
  const talk = talkFor(null, withReplies ? replies : [], counter.closing);
  const reading = { talk, index: talk.items.length - 1, message: null, page: null };
  return { item: talk.items[reading.index], drawn: drawParts(asDoc(new FakeDocument()), counter, reading, hands) };
}

const exit = parts(true);
assert.equal(quietNow(counter, exit.item, false), false, 'the exit line is on the slip');
assert.equal(asFake(exit.drawn.choices).querySelector('div.intro-step'), null, 'no step under the exit line');
const goOn = asFake(exit.drawn.slip).all().find((e: FakeElement) => e.dataset['action'] === 'go_on');
assert.ok(goOn !== undefined, 'Go on clears the slip');
goOn.click();
assert.equal(cleared, 1);

const after = parts(false);
assert.ok(quietNow(counter, after.item, false));
assert.notEqual(asFake(after.drawn.choices).querySelector('div.intro-step'), null, 'once the slip is clear, the step shows');
