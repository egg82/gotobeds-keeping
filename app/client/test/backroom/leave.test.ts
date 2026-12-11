// Opening a night's working and going back costs nothing (docs/decisions/teaching.md, "Minigames teach by trying, not by
// text"): for every kind of night work, guided First or not, the Back control and Escape leave with no answer and send
// nothing, and Back is live before the commit.
import assert from 'node:assert/strict';
import type { BottleView, ForgettingView, Outcome, StateView, ThreadingView, UnthreadingView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { BottleState } from '../../src/bottle/state';
import { figure } from '../../src/counter/figure';
import { ForgettingState } from '../../src/forgetting/state';
import { StateStack } from '../../src/shell/stack';
import { ThreadingState } from '../../src/threading/state';
import { UnthreadingState } from '../../src/unthreading/state';
import { FakeDocument, FakeElement, asDom, serve, stubObserver } from '../dom';
import bottleJson from '../bottle/fixtures/first.json';
import forgettingJson from '../forgetting/fixtures/first.json';
import threadingJson from '../threading/fixtures/kit_keeping.json';
import unthreadingJson from '../unthreading/fixtures/first.json';
import unthreadNightJson from '../unthreading/fixtures/release_night.json';

stubObserver();
const at = { saveId: 7, commands: 3 };
const [slip] = backRoomFrom(unthreadNightJson as StateView).releases;
assert.ok(slip !== undefined);
const base = { visit: slip.visit, title: slip.title, who: slip.who, due: slip.due, price: [], sidePrice: null };

type Make = (stack: StateStack, guided: boolean, onDone: (o: Outcome | null) => void) => void;
const kinds: Record<string, Make> = {
  threading: (stack, guided, onDone) => {
    const table = threadingJson as ThreadingView;
    stack.push(new ThreadingState(stack, { ...at, table: guided ? table : { ...table, guide: [] },
      job: { ...base, tie: { kind: 'thread', visit: base.visit }, threading: table.id, first: guided } }, onDone));
  },
  unthreading: (stack, guided, onDone) => {
    const table = unthreadingJson as UnthreadingView;
    stack.push(new UnthreadingState(stack, { ...at, table: guided ? table : { ...table, guide: [] },
      job: { ...base, release: table.id, first: guided, later: '' } }, onDone));
  },
  bottle: (stack, guided, onDone) => {
    const table = bottleJson as BottleView;
    stack.push(new BottleState(stack, { ...at, table: guided ? table : { ...table, guide: [] },
      job: { ...base, calling: table.id, years: figure('−3 years', 'Costs 3 years', 'Sealing'), held: {}, first: guided } }, onDone));
  },
  forgetting: (stack, guided, onDone) => {
    const table = forgettingJson as ForgettingView;
    stack.push(new ForgettingState(stack, { ...at, table: guided ? table : { ...table, guide: [] },
      job: { ...base, forgetting: table.id, blanks: [], first: guided } }, onDone));
  },
};

for (const [kind, make] of Object.entries(kinds)) {
  for (const guided of [true, false]) {
    for (const how of ['Back', 'Escape']) {
      const label = `${kind}, ${guided ? 'guided' : 'unguided'}, ${how}`;
      const doc = new FakeDocument();
      const root = new FakeElement('main', doc);
      const stack = new StateStack(asDom(root));
      const done: (Outcome | null)[] = [];
      const server = serve();
      make(stack, guided, (o) => done.push(o));
      const layer = root.kids[0] as FakeElement;
      const back = layer.querySelector<FakeElement>('[data-key="back"]');
      assert.ok(back !== null, `${label}: Back is drawn`);
      assert.equal(back.attrs['aria-disabled'], undefined, `${label}: Back is live before the commit`);
      if (how === 'Back') back.click(); else doc.press('Escape');
      assert.equal(stack.depth, 0, `${label}: the page closes`);
      assert.deepEqual(done, [null], `${label}: the room is handed no answer`);
      assert.deepEqual(server.posted, [], `${label}: nothing is sent`);
      server.restore();
    }
  }
}
