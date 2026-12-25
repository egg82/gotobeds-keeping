// A screen that closes itself after a wait (an answer, a timer) removes itself and nothing else: whatever else is on top
// by then, or nothing, stays. A player who leaves while a commit is out still has its answer handed on.
import assert from 'node:assert/strict';
import type { CaseView, CommandResult, Outcome, Screen, StateView } from '../../src/api';
import { WorkingState } from '../../src/backroom/working';
import { counterFrom } from '../../src/counter/facts';
import { OpeningState } from '../../src/counter/opening/opening';
import { DiagnosisState } from '../../src/diagnosis/state';
import { StateStack, type PageState } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, holdFetch, stubObserver, tap } from '../dom';
import caseJson from '../diagnosis/fixtures/case_bryony.json';
import bryonyState from '../counter/fixtures/bryony_state.json';
import namedResult from '../opening/fixtures/named_result.json';

stubObserver();
const under: PageState = { covers: true, enter() {}, exit() {} };
const sheet: PageState = { covers: false, enter() {}, exit() {} };

function shop() {
  const doc = new FakeDocument();
  (globalThis as { document?: unknown }).document = doc; // a sheet's exit lets go of the page's own document
  const root = new FakeElement('main', doc);
  const stack = new StateStack(asDom(root));
  stack.push(under);
  return { doc, root, stack, top: () => root.kids.at(-1) as FakeElement };
}

// The stack takes a state out wherever it lies, and does nothing once it has left.
{
  const { stack } = shop();
  const late: PageState = { covers: false, enter() {}, exit() {} };
  stack.push(late);
  stack.push(sheet);
  stack.remove(late);
  assert.deepEqual([stack.depth, stack.top()], [2, sheet], 'the sheet over it stays');
  stack.remove(late);
  assert.equal(stack.depth, 2, 'a state already gone takes nothing with it');
}

class Surface extends WorkingState {
  protected get firstRuns(): boolean { return false; }
  protected get walks(): boolean { return true; }
  protected plan(): Screen { return { screen: 'back_room', table: null }; }
  protected surface(doc: Document): HTMLElement {
    const box = doc.createElement('div');
    const go = doc.createElement('button');
    go.className = 'go';
    go.addEventListener('click', () => void this.commit(go, { saveId: 7, commands: 3 }, 'burn', {}));
    box.append(go);
    return box;
  }
}

const bryony = counterFrom(bryonyState as StateView);
const table = caseJson as CaseView;
type Make = (stack: StateStack, onDone: (o: Outcome | null) => void) => PageState;
const commits: Record<string, [Make, string]> = {
  diagnosis: [(stack, onDone) => new DiagnosisState(stack, { saveId: 7, commands: 3, visit: bryony.visit!, table, script: null }, onDone,
    { marks: {}, condition: table.conditions[0]!.id, remedy: table.remedies[0]!.id }), '[data-key="commit"]'],
  'a night working': [(stack, onDone) => new Surface(stack, onDone), '.go'],
};
const answers: [number, Outcome['kind']][] = [[409, 'stale'], [500, 'failed'], [200, 'played']];
for (const [name, [make, go]] of Object.entries(commits)) {
  for (const [status, kind] of answers) {
    const { doc, stack, top } = shop();
    const server = holdFetch();
    const done: (string | null)[] = [];
    stack.push(make(stack, (o) => done.push(o?.kind ?? null)));
    tap(top(), go);
    doc.press('Escape');
    await server.answer(status, namedResult as CommandResult);
    assert.deepEqual([stack.depth, stack.top()], [1, under], `${name}, ${status}: left while sending, the screen beneath stays`);
    assert.deepEqual(done, [null, kind], `${name}, ${status}: the late answer is still handed on`);
    server.restore();
  }
}

// The opening clears on a timer: what was opened meanwhile stays, and so does what lies beneath it.
{
  const { stack, top } = shop();
  const timers: (() => void)[] = [];
  const real = globalThis.setTimeout;
  const opening = new OpeningState(stack, counterFrom((namedResult as CommandResult).state), () => {}, 99);
  stack.push(opening);
  globalThis.setTimeout = ((fn: () => void) => timers.push(fn)) as unknown as typeof setTimeout; // holds the timer -- the test runs it
  tap(top(), '.open');
  globalThis.setTimeout = real;
  stack.push(sheet);
  timers.forEach((fn) => fn());
  assert.deepEqual([stack.depth, stack.top()], [2, sheet], 'the sheet opened while the opening cleared stays');
}
