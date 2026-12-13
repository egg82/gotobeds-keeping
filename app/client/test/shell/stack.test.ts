import assert from 'node:assert/strict';
import { StateStack, type PageState } from '../../src/shell/stack';

// Just enough of the DOM for the stack: elements that can be appended, inserted and removed.
class FakeElement {
  className = '';
  children: FakeElement[] = [];
  parent: FakeElement | null = null;
  scrollTop = 0;
  inner: { scrollTop: number }[] = [];
  readonly ownerDocument = { createElement: () => new FakeElement() };
  append(child: FakeElement): void {
    child.parent = this;
    this.children.push(child);
  }
  insertBefore(child: FakeElement, before: FakeElement | null): void {
    child.parent = this;
    const at = before === null ? this.children.length : this.children.indexOf(before);
    this.children.splice(at, 0, child);
  }
  get isConnected(): boolean {
    return this.parent !== null;
  }
  querySelectorAll(): { scrollTop: number }[] {
    return this.inner;
  }
  remove(): void {
    for (const el of [this, ...this.inner]) el.scrollTop = 0; // a browser resets a scroller taken out of the page
    if (this.parent) this.parent.children = this.parent.children.filter((c) => c !== this);
    this.parent = null;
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
const names = (): string[] => root.children.map((c) => c.className.trim());
assert.deepEqual(names(), ['layer counter', 'layer sheet'], 'a sheet leaves the counter showing');
stack.push(state('surface', true, log));
assert.deepEqual(names(), ['layer surface'], 'a covering state takes the surface alone: what lies beneath leaves the page');
assert.equal(stack.depth, 3);

stack.pop();
assert.deepEqual(names(), ['layer counter', 'layer sheet'], 'popping brings back what lay beneath, in its order');
stack.pop();
assert.equal(stack.top(), counter);
assert.equal(root.children.length, 1);

// A layer taken out under a covering state comes back scrolled where it was left.
// (node has no ResizeObserver: this one reports a size as soon as it is asked to watch)
(globalThis as { ResizeObserver?: unknown }).ResizeObserver = class {
  constructor(private readonly report: () => void) {}
  observe(): void { this.report(); }
  disconnect(): void {}
};
const scroller = { scrollTop: 180 };
const counterLayer = root.children[0] as FakeElement;
counterLayer.inner = [scroller, { scrollTop: 0 }];
counterLayer.scrollTop = 90; // the layer itself scrolls on a phone
stack.push(state('surface', true, log));
assert.equal(scroller.scrollTop, 0, 'control: taking the layer out of the page resets its scroller');
stack.pop();
assert.equal(counterLayer.scrollTop, 90, 'popping the covering state restores a scrolling layer too');
assert.equal(scroller.scrollTop, 180, 'popping the covering state restores the covered layer\'s scroll');
delete (globalThis as { ResizeObserver?: unknown }).ResizeObserver;
stack.replace(state('backroom', true, log));
assert.equal(stack.depth, 1);
assert.match(root.children[0]!.className, /backroom/);
assert.equal(stack.pop()?.covers, true);
assert.equal(stack.pop(), undefined, 'popping an empty stack does nothing');
assert.deepEqual(log, [
  'enter counter', 'enter sheet', 'enter surface', 'exit surface', 'exit sheet', 'enter surface', 'exit surface',
  'exit counter', 'enter backroom',
  'exit backroom',
]);

// The hearing: each field from the topmost state that gives it, told to the listener on every push, pop and retune.
const heard: string[] = [];
const sounds = new StateStack(new FakeElement() as unknown as HTMLElement); // a fake DOM node -- node has no DOM
let weather: string | null = 'rain';
const hearing = (h: PageState['hearing']): PageState => ({ ...state('s', true, []), hearing: h });
sounds.onHearing((h) => heard.push(`${h.place}/${h.weather}`));
sounds.push(hearing(() => ({ place: 'shop', weather })));
sounds.push(state('sheet', false, []));
sounds.push(hearing(() => ({ place: 'back' })));
weather = 'fog';
sounds.retune();
sounds.pop();
assert.deepEqual(heard, ['null/null', 'shop/rain', 'shop/rain', 'back/rain', 'back/fog', 'shop/fog'],
  'a sheet changes nothing; the back room takes the weather from the counter beneath it');
