// The threading page state as the player meets it, over a fake DOM and a stand-in server: the guided First that steps
// through the ring and holds the answer for its walk-through, and the unguided ring that leaves on Escape, shakes when
// the shop refuses and hands the room the answer. Pins what the page does so moving its shared parts (backroom/working.ts)
// changes none of it.
import assert from 'node:assert/strict';
import type { Outcome, ThreadingView } from '../../src/api';
import { StateStack } from '../../src/shell/stack';
import { ThreadingState, type Job } from '../../src/threading/state';
import { FakeDocument, FakeElement, asDom, closingOf, serve, settle, stubObserver, tap } from '../dom';
import kitJson from './fixtures/kit_keeping.json';

stubObserver();
const table = kitJson as ThreadingView;
const thread: Job = { tie: { kind: 'thread', visit: 'v_kit' }, threading: 'kit_keeping', title: 'Kit', who: 'Wat',
  due: 'Friday', price: ['Takes the night'], sidePrice: null, first: true };

/** The same case with no guide: a keeping after the First plays unguided. */
const unguided: ThreadingView = { ...table, guide: [] };

function open(job: Job, ...replies: { status: number; body?: unknown }[]) {
  return openOn(table, job, ...replies);
}

function openOn(on: ThreadingView, job: Job, ...replies: { status: number; body?: unknown }[]) {
  const doc = new FakeDocument();
  const root = new FakeElement('main', doc);
  const stack = new StateStack(asDom(root));
  const done: (Outcome | null)[] = [];
  const server = serve(...replies);
  stack.push(new ThreadingState(stack, { saveId: 7, commands: 3, job, table: on }, (o) => done.push(o)));
  return { doc, stack, done, server, layer: root.kids[0] as FakeElement };
}
const hasKey = (layer: FakeElement, key: string): boolean => layer.querySelector(`[data-key="${key}"]`) !== null;
const cls = (layer: FakeElement, key: string): string => layer.querySelector<FakeElement>(`[data-key="${key}"]`)?.className ?? '';
const focusedKey = (doc: FakeDocument): string | undefined => doc.focused?.dataset['key'];

// The layer takes the scale and its class; the guided First lights the first charm, which holds focus.
{
  const { doc, layer, stack } = open(thread);
  assert.ok(layer.classList.contains('threading-layer'));
  assert.equal(layer.dataset['layout'], 'wide');
  assert.equal(layer.style.props['--u'], '5');
  assert.equal(focusedKey(doc), 'charm-tooth');
  assert.match(cls(layer, 'charm-tooth'), /target/);
  assert.equal(layer.querySelector<FakeElement>('.now')?.text, 'Thread the milk tooth.');

  // Nothing but the lit step acts: another charm shakes and changes nothing.
  tap(layer, '[data-key="charm-bit"]');
  assert.match(cls(layer, 'charm-bit'), /refused/);
  assert.equal(layer.querySelector<FakeElement>('[data-key="back"]')?.attrs['aria-disabled'], undefined, 'Back stays live before the commit');
  stack.pop();
  assert.equal((doc.listeners['keydown'] ?? []).length, 0, 'leaving the page takes its key listener off');
}

// With the step's charm in hand the place is what glows, and the line says so; a tap on the place puts the next charm's line back.
{
  const { layer } = open(thread);
  tap(layer, '[data-key="charm-tooth"]');
  assert.equal(layer.querySelector<FakeElement>('.now')?.text, 'Put it on the glowing place.');
  tap(layer, '[data-key="place-0"]');
  assert.equal(layer.querySelector<FakeElement>('.now')?.text, 'Thread the bridle bit beside the tooth.', 'the next charm is told as a charm again');
}

// The guided First, step by step; the tie is held for the walk-through, then handed to the room on the way back.
{
  const { doc, layer, stack, done, server } = open(thread, { status: 200, body: { state: 'after' } });
  for (const [pick, place, next] of [['charm-tooth', 'place-0', 'charm-bit'], ['charm-bit', 'place-1', 'charm-grass'],
    ['charm-grass', 'place-3', 'charm-feather'], ['charm-feather', 'place-2', 'commit']] as const) {
    assert.equal(focusedKey(doc), pick);
    tap(layer, `[data-key="${pick}"]`);
    assert.equal(focusedKey(doc), place);
    tap(layer, `[data-key="${place}"]`);
    assert.equal(focusedKey(doc), next);
  }
  assert.match(cls(layer, 'place-1'), /place/);
  tap(layer, '[data-key="commit"]');
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.deepEqual(server.posted, [{ url: '/api/saves/7/commands', body: { after: 3, kind: 'thread',
    payload: { visit: 'v_kit', charms: ['tooth', 'bit', 'feather', 'grass'] } } }], 'one command, however often it was tapped');
  assert.equal(stack.depth, 1, 'the page stays up for the walk-through');
  assert.deepEqual(done, []);
  assert.deepEqual(closingOf(layer), { line: table.done, shape: ['p', 'button'], live: ['Back to the back room'] }, 'one line, one way back');
  assert.ok(!hasKey(layer, 'commit'));
  assert.equal(focusedKey(doc), 'leave');
  doc.press('Escape');
  assert.equal(stack.depth, 1, 'Escape does not skip the walk-through');
  tap(layer, '[data-key="leave"]');
  assert.equal(stack.depth, 0);
  assert.deepEqual(done, [{ kind: 'played', result: { state: 'after' } }]);
  server.restore();
}

// Unguided: Escape leaves with nothing; a tapped charm keeps focus; the rules stay open across a redraw.
{
  const { doc, layer, stack, done, server } = openOn(unguided, thread);
  assert.ok(layer.querySelector('details.rules') !== null, 'unguided, the rules are on offer');
  layer.querySelector<FakeElement>('details.rules')!.open = true;
  tap(layer, '[data-key="charm-bit"]');
  assert.equal(focusedKey(doc), 'charm-bit');
  assert.match(cls(layer, 'charm-bit'), /set/);
  assert.equal(layer.querySelector<FakeElement>('details.rules')?.open, true);
  tap(layer, '[data-key="charm-bit"]');
  assert.doesNotMatch(cls(layer, 'charm-bit'), /set/, 'tapping the charm in hand puts it down');
  doc.press('Escape');
  assert.equal(stack.depth, 0);
  assert.deepEqual(done, [null]);
  assert.deepEqual(server.posted, []);
  server.restore();
}

// Unguided: an unfinished ring cannot be tied; a refusal shakes the control and keeps the ring; an answer ends the page.
{
  const { layer, stack, done, server } = openOn(unguided, thread, { status: 422, body: { error: 'x' } },
    { status: 409 });
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.match(cls(layer, 'commit'), /refused/);
  assert.deepEqual(server.posted, [], 'a ring with an empty place sends nothing');
  for (const [charm, at] of [['tooth', 0], ['bit', 1], ['feather', 2], ['grass', 3]] as const) {
    tap(layer, `[data-key="charm-${charm}"]`);
    tap(layer, `[data-key="place-${at}"]`);
  }
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.equal(server.posted.length, 1);
  assert.match(cls(layer, 'commit'), /refused/);
  assert.equal(stack.depth, 1, 'a refused tie leaves the page up');
  assert.match(cls(layer, 'charm-bit'), /threaded/, 'and the ring stays for another try');
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.equal(server.posted.length, 2);
  assert.equal(stack.depth, 0, 'an unguided answer goes straight back to the room');
  assert.deepEqual(done, [{ kind: 'stale' }]);
  server.restore();
}

// A server error says it failed, with no shake of a refusal, and the next tie sends the same `thread`.
{
  const { layer, done, server } = openOn(unguided, thread, { status: 500 }, { status: 200, body: { state: 'after' } });
  for (const [charm, at] of [['tooth', 0], ['bit', 1], ['feather', 2], ['grass', 3]] as const) {
    tap(layer, `[data-key="charm-${charm}"]`);
    tap(layer, `[data-key="place-${at}"]`);
  }
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.doesNotMatch(cls(layer, 'commit'), /refused/);
  assert.ok(layer.querySelector('.notice') !== null, 'the page says the shop failed');
  assert.deepEqual(done, []);
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.deepEqual(server.posted.map((p) => p.body), [
    { after: 3, kind: 'thread', payload: { visit: 'v_kit', charms: ['tooth', 'bit', 'feather', 'grass'] } },
    { after: 3, kind: 'thread', payload: { visit: 'v_kit', charms: ['tooth', 'bit', 'feather', 'grass'] } },
  ]);
  assert.equal(done.length, 1);
  server.restore();
}

// A daylight knot (the table's `everyday`): over the counter by day, its way back is to the counter, no live verdict and
// a Tie off never greyed; tying off sends `daylight` with the charms in place order as its plan, and a miss shows the
// asker's line until the ring changes.
{
  const knot: Job = { tie: { kind: 'daylight', visit: 'wilf_knot' }, threading: 'kit_keeping', title: 'A knotted thread',
    who: 'Wilf Saberton', due: '', price: ['Takes 1 hour'], sidePrice: null, first: true };
  const line = { id: 'wilf_knot_miss', speaker: { kind: 'villager', id: 'wilf', name: 'Wilf Saberton' }, mood: 'neutral',
    spans: [{ text: "That's not how Ebba did them.", points_at: [], cue: null }] };
  const { layer, stack, server } = openOn({ ...unguided, everyday: true }, knot,
    { status: 422, body: { error: 'uncalled', line } }, { status: 200, body: { state: 'after' } });
  assert.ok(layer.querySelector('.th.counter-day') !== null && layer.querySelector('.th.planks') === null);
  assert.equal(layer.querySelector<FakeElement>('[data-key="back"]')?.text, 'Back to the counter');
  assert.equal(layer.querySelector('.th-read .th-reading'), null, 'an unguided knot reads no verdict');
  for (const [charm, at] of [['tooth', 0], ['feather', 1], ['bit', 2], ['grass', 3]] as const) {
    tap(layer, `[data-key="charm-${charm}"]`);
    tap(layer, `[data-key="place-${at}"]`);
  }
  assert.equal(layer.querySelector<FakeElement>('[data-key="commit"]')?.attrs['aria-disabled'], undefined, 'a ring that frees still offers Tie off');
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.equal(layer.querySelector<FakeElement>('.th-miss')?.text, "Wilf Saberton: That's not how Ebba did them.");
  assert.equal(stack.depth, 1, 'a miss leaves the knot up for another try');
  tap(layer, '[data-key="clear"]');
  assert.equal(layer.querySelector('.th-miss'), null, 'the line goes once the ring changes');
  for (const [charm, at] of [['tooth', 0], ['bit', 1], ['feather', 2], ['grass', 3]] as const) {
    tap(layer, `[data-key="charm-${charm}"]`);
    tap(layer, `[data-key="place-${at}"]`);
  }
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.deepEqual(server.posted.map((p) => p.body), [
    { after: 3, kind: 'daylight', payload: { visit: 'wilf_knot', plan: ['tooth', 'feather', 'bit', 'grass'] } },
    { after: 3, kind: 'daylight', payload: { visit: 'wilf_knot', plan: ['tooth', 'bit', 'feather', 'grass'] } }]);
  assert.equal(stack.depth, 0);
  server.restore();
}
