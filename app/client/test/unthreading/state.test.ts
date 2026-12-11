// The releasing page state as the player meets it, over a fake DOM and a stand-in server: the guided First that holds the
// answer for its walk-through, and the unguided plan that leaves on Escape, shakes when the shop refuses and hands the
// room the answer. Pins what the page does so moving its shared parts (backroom/working.ts) changes none of it.
import assert from 'node:assert/strict';
import type { Outcome, StateView, UnthreadingView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { StateStack } from '../../src/shell/stack';
import { UnthreadingState, type Job } from '../../src/unthreading/state';
import { FakeDocument, FakeElement, asDom, closingOf, serve, settle, stubObserver, tap } from '../dom';
import firstJson from './fixtures/first.json';
import laterJson from './fixtures/later_night.json';

stubObserver();
const table = firstJson as UnthreadingView;
// Gran's releasing on the night it falls due, captured over the shipped content: the morning it sleeps through has Wat and
// Bryony in it, so the slip names them.
const [slip] = backRoomFrom(laterJson as StateView).releases;
assert.ok(slip !== undefined);
const later = slip.later;
assert.equal(later, 'Wat Fenner and Bryony Teale come back in the afternoon.', 'the shipped night names who comes back');
const job: Job = { visit: slip.visit, release: 'first', first: true, title: slip.title, who: slip.who, due: slip.due, price: slip.price,
  later };

function open(at: Job, ...replies: { status: number; body?: unknown }[]) {
  const doc = new FakeDocument();
  const root = new FakeElement('main', doc);
  const stack = new StateStack(asDom(root));
  const done: (Outcome | null)[] = [];
  const server = serve(...replies);
  stack.push(new UnthreadingState(stack, { saveId: 7, commands: 3, job: at, table }, (o) => done.push(o)));
  return { doc, stack, done, server, layer: root.kids[0] as FakeElement };
}
const cls = (layer: FakeElement, key: string): string => layer.querySelector<FakeElement>(`[data-key="${key}"]`)?.className ?? '';
const focusedKey = (doc: FakeDocument): string | undefined => doc.focused?.dataset['key'];

// The layer takes the scale and its class; the guided First lights the lead, which holds focus; nothing else acts.
{
  const { doc, layer, stack } = open(job);
  assert.ok(layer.classList.contains('threading-layer'));
  assert.equal(layer.dataset['layout'], 'wide');
  assert.equal(layer.style.props['--u'], '5');
  assert.equal(focusedKey(doc), 'place-3');
  assert.match(cls(layer, 'place-3'), /target/);
  tap(layer, '[data-key="place-0"]');
  assert.match(cls(layer, 'place-0'), /refused/);
  tap(layer, '[data-key="commit"]');
  assert.match(cls(layer, 'commit'), /refused/);
  assert.equal(layer.querySelector<FakeElement>('[data-key="back"]')?.attrs['aria-disabled'], undefined, 'Back stays live before the commit');
  assert.equal(layer.querySelector<FakeElement>('.later')?.text, later);
  stack.pop();
  assert.equal((doc.listeners['keydown'] ?? []).length, 0, 'leaving the page takes its key listener off');
}

// The guided First: the lead comes off, the release is sent once, and the answer is held for the walk-through.
{
  const { doc, layer, stack, done, server } = open(job, { status: 200, body: { state: 'after' } });
  tap(layer, '[data-key="place-3"]');
  assert.equal(focusedKey(doc), 'commit');
  assert.match(cls(layer, 'place-3'), /place/);
  tap(layer, '[data-key="commit"]');
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.deepEqual(server.posted, [{ url: '/api/saves/7/commands', body: { after: 3, kind: 'unthread',
    payload: { visit: slip.visit, charms: ['lead'] } } }], 'one command, however often it was tapped');
  assert.equal(stack.depth, 1, 'the page stays up for the walk-through');
  assert.deepEqual(done, []);
  assert.deepEqual(closingOf(layer), { line: table.done, shape: ['p', 'button'], live: ['Back to the back room'] }, 'one line, one way back');
  assert.ok(layer.querySelector('[data-key="commit"]') === null);
  assert.equal(focusedKey(doc), 'leave');
  doc.press('Escape');
  assert.equal(stack.depth, 1, 'Escape does not skip the walk-through');
  tap(layer, '[data-key="leave"]');
  assert.equal(stack.depth, 0);
  assert.deepEqual(done, [{ kind: 'played', result: { state: 'after' } }]);
  server.restore();
}

// Unguided: Undo and Start again work the plan, the rules stay open across a redraw, Escape leaves with nothing.
{
  const { doc, layer, stack, done, server } = open({ ...job, first: false });
  layer.querySelector<FakeElement>('details.rules')!.open = true;
  tap(layer, '[data-key="place-1"]');
  assert.equal(focusedKey(doc), 'place-1');
  assert.equal(layer.querySelector<FakeElement>('details.rules')?.open, true);
  assert.equal(layer.querySelector<FakeElement>('.pencil')?.kids.some((k) => typeof k !== 'string' && k.className === 'on'), true);
  tap(layer, '[data-key="undo"]');
  assert.equal(layer.querySelector<FakeElement>('.pencil')?.kids.some((k) => typeof k !== 'string' && k.className === 'on'), false);
  tap(layer, '[data-key="place-2"]');
  tap(layer, '[data-key="clear"]');
  assert.match(cls(layer, 'place-2'), /place/);
  assert.equal(layer.querySelector<FakeElement>('.sleep')?.attrs['aria-label'], 'Pencilled: 0 of 1 hours of sleep');
  doc.press('Escape');
  assert.equal(stack.depth, 0);
  assert.deepEqual(done, [null]);
  assert.deepEqual(server.posted, []);
  server.restore();
}

// Unguided: a refused or unreachable release shakes the control and keeps the plan; an answer ends the page.
{
  const { layer, stack, done, server } = open({ ...job, first: false }, { status: 422, body: { error: 'x' } },
    { status: 500 }, { status: 409 });
  tap(layer, '[data-key="place-3"]');
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.deepEqual(server.posted[0]?.body, { after: 3, kind: 'unthread', payload: { visit: slip.visit, charms: ['lead'] } });
  assert.match(cls(layer, 'commit'), /refused/);
  assert.equal(stack.depth, 1, 'a refused release leaves the page up');
  assert.match(layer.querySelector<FakeElement>('[data-key="place-3"]')?.attrs['aria-label'] ?? '', /pencilled off 1/);
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.equal(server.posted.length, 2);
  assert.equal(stack.depth, 1, 'so does an unreachable shop');
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.equal(server.posted.length, 3);
  assert.equal(stack.depth, 0, 'an unguided answer goes straight back to the room');
  assert.deepEqual(done, [{ kind: 'stale' }]);
  server.restore();
}
