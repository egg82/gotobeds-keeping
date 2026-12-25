// The front sheets over the lane (the saves board, the other-device tag, settings): one tap is one command, and what a
// sheet shows is what its next command does.
import assert from 'node:assert/strict';
import { SavesSheet } from '../../src/front/saves';
import { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, holdFetch, stubObserver, tap } from '../dom';

stubObserver();

function lane() {
  const doc = new FakeDocument();
  (globalThis as { document?: unknown }).document = doc; // a sheet's exit lets go of the page's own document
  const root = new FakeElement('main', doc);
  const stack = new StateStack(asDom(root));
  return { doc, stack, top: () => root.kids.at(-1) as FakeElement };
}

// A double tap on New save makes one save.
{
  const { stack, top } = lane();
  const server = holdFetch();
  const opened: number[] = [];
  stack.push(new SavesSheet(stack, { saves: [], max_saves: 5 }, () => {}, { open: (id) => opened.push(id) }));
  tap(top(), '.add');
  tap(top(), '.add');
  assert.deepEqual(server.asked, ['/api/saves'], 'one tap, one save');
  await server.answer(200, { save_id: 4 });
  assert.deepEqual(opened, [4]);
  server.restore();
}
