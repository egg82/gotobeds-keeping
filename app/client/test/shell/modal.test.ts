// The stack as the keyboard meets it: only the layer on top is in reach, a state clearing itself away gives the layer
// beneath back at once, and a layer that leaves hands the focus to the control it was laid from, or to the one now doing
// its job. The fake document holds no focus rules, so a removed control's focus is moved to the body by hand.
import assert from 'node:assert/strict';
import { StateStack, type PageState } from '../../src/shell/stack';
import { asDom, asFake, FakeDocument, FakeElement } from '../dom';

const doc = new FakeDocument();
const root = new FakeElement('main', doc);
const stack = new StateStack(asDom(root));
const control = (action: string): FakeElement => {
  const b = doc.createElement('button');
  b.dataset['action'] = action;
  return b;
};
let counter!: FakeElement;
const calendar = control('calendar');
stack.push({ covers: true, exit: () => {}, enter: (layer) => { counter = asFake(layer); counter.append(control('menu'), calendar); } });
const reach = (): boolean[] => root.all().filter((e) => e.classList.contains('layer')).map((e) => !(e as unknown as { inert?: boolean }).inert); // a field the fake does not declare -- the stack sets it as the browser's
const sheet = (): PageState & { clearing: boolean } => ({ covers: false, clearing: false, enter: () => {}, exit: () => {} });
const close = (): void => {
  doc.focused = doc.body;
  stack.pop();
};

calendar.focus();
stack.push(sheet());
assert.deepEqual(reach(), [false, true], 'the layer beneath a sheet is out of reach');
close();
assert.deepEqual(reach(), [true]);
assert.equal(doc.focused, calendar, 'closing hands the focus back to the control that opened it');

stack.push(sheet());
const redrawn = control('calendar');
calendar.remove();
counter.append(redrawn);
close();
assert.equal(doc.focused, redrawn, 'a control drawn again takes it in the old one\'s place');

stack.push(sheet());
redrawn.remove();
close();
assert.equal(doc.focused?.dataset['action'], 'menu', 'with none left to do its job, the first live control');

const opening = sheet();
stack.push(opening);
opening.clearing = true;
stack.reach();
assert.deepEqual(reach(), [true, false], 'what a clearing state leaves is usable as it goes');
