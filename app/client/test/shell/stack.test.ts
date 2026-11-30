import assert from 'node:assert/strict';
import { StateStack, type PageState } from '../../src/shell/stack';

// Just enough of the DOM for the stack: elements that can be appended, removed and hidden.
class FakeElement {
  hidden = false;
  className = '';
  children: FakeElement[] = [];
  parent: FakeElement | null = null;
  readonly ownerDocument = { createElement: () => new FakeElement() };
  append(child: FakeElement): void {
    child.parent = this;
    this.children.push(child);
  }
  remove(): void {
    if (this.parent) this.parent.children = this.parent.children.filter((c) => c !== this);
  }
}

function state(name: string, covers: boolean, log: string[]): PageState {
  return {
    covers,
    enter: (layer) => { log.push(`enter ${name}`); layer.className += ` ${name}`; },
    exit: () => log.push(`exit ${name}`),
  };
}

const log: string[] = [];
const root = new FakeElement();
const stack = new StateStack(root as unknown as HTMLElement); // a fake DOM node -- node has no DOM
const counter = state('counter', true, log);
stack.push(counter);
stack.push(state('sheet', false, log));
assert.deepEqual(root.children.map((c) => c.hidden), [false, false], 'a sheet leaves the counter showing');
stack.push(state('surface', true, log));
assert.deepEqual(root.children.map((c) => c.hidden), [true, true, false], 'a covering state takes the surface alone');
assert.equal(stack.depth, 3);

stack.pop();
assert.deepEqual(root.children.map((c) => c.hidden), [false, false], 'popping brings back what lay beneath');
stack.pop();
assert.equal(stack.top(), counter);
assert.equal(root.children.length, 1);

stack.replace(state('backroom', true, log));
assert.equal(stack.depth, 1);
assert.match(root.children[0]!.className, /backroom/);
assert.equal(stack.pop()?.covers, true);
assert.equal(stack.pop(), undefined, 'popping an empty stack does nothing');
assert.deepEqual(log, [
  'enter counter', 'enter sheet', 'enter surface', 'exit surface', 'exit sheet', 'exit counter', 'enter backroom',
  'exit backroom',
]);
