// A shelf's clue is told to the server until the server has it: a find_clue that failed goes again when the shelves
// are next opened, and one that was played does not.
import assert from 'node:assert/strict';
import type { CommandResult } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { ShelvesSheet } from '../../src/counter/shelves/sheet';
import { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, stubObserver } from '../dom';
import emptyCounter from '../counter/fixtures/empty_counter.json';

stubObserver();
const counter = counterFrom((emptyCounter as CommandResult).state);
const orders = { ebba: [...counter.shelves[1]!.jars].sort((a, b) => a.mark - b.mark).map((j) => j.id) };
const doc = new FakeDocument();
(globalThis as { document?: unknown }).document = doc; // a sheet's exit lets go of the page's own document
const stack = new StateStack(asDom(new FakeElement('main', doc)));

const sent: ((played: boolean) => void)[] = [];
const open = (): void => {
  stack.pop();
  stack.push(new ShelvesSheet(stack, counter, (kind, _payload, then) => { if (kind === 'find_clue') sent.push(then ?? (() => {})); }, orders));
};
open();
assert.equal(sent.length, 1, 'the clue shown is told');
sent[0]!(false);
open();
assert.equal(sent.length, 2, 'a failed telling goes again');
sent[1]!(true);
open();
assert.equal(sent.length, 2, 'a clue the server has is not told twice');
