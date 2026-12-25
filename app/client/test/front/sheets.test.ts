// The front sheets over the lane (the saves board, the other-device tag, settings): one tap is one command, and what a
// sheet shows is what its next command does.
import assert from 'node:assert/strict';
import type { SaveList } from '../../src/api';
import { DeviceSheet } from '../../src/front/device';
import { SavesSheet } from '../../src/front/saves';
import { SettingsSheet } from '../../src/front/settings';
import { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, holdFetch, stubObserver, tap } from '../dom';
import savesThree from './fixtures/saves_three.json';

stubObserver();
(globalThis as { window?: unknown }).window = { location: { origin: 'http://shop' }, setTimeout: () => 0, clearTimeout: () => {} };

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

// A late answer redraws the sheet under the finger: the field or slider in use keeps the focus, and its caret.
{
  const { doc, stack, top } = lane();
  const server = holdFetch();
  stack.push(new DeviceSheet(stack, true, null, () => {}, () => {}));
  const before = top().querySelector<FakeElement>('.codein') as FakeElement;
  before.focus();
  before.input('WXYZ');
  before.selectionStart = 2;
  await server.answer(200, { account: true });
  await server.answer(200, { saves: [], max_saves: 5 });
  await server.answer(200, { code: 'AAAA-BBBB', expires_in_s: 600 });
  const after = top().querySelector<FakeElement>('.codein') as FakeElement;
  assert.notEqual(after, before, 'the sheet was redrawn');
  assert.deepEqual([doc.activeElement === after, after.value, after.selectionStart], [true, 'WXYZ', 2], 'the code field keeps focus and caret');
  server.restore();
}
{
  const { doc, stack, top } = lane();
  (doc as { documentElement: unknown }).documentElement = Object.assign(new FakeElement('html', doc), { ownerDocument: doc });
  const server = holdFetch();
  stack.push(new SettingsSheet(stack, () => {}, 1));
  const before = top().querySelector<FakeElement>('.set-volume') as FakeElement;
  before.focus();
  await server.answer(200, { introductions: { on: true } });
  const after = top().querySelector<FakeElement>('.set-volume') as FakeElement;
  assert.notEqual(after, before, 'the sheet was redrawn');
  assert.ok(doc.activeElement === after, 'the volume slider keeps focus');
  server.restore();
}

// Keep, after Remove: the focus goes back to that save's Remove.
{
  const { doc, stack, top } = lane();
  stack.push(new SavesSheet(stack, savesThree.body as SaveList, () => {}, { open: () => {} }));
  top().querySelectorAll<FakeElement>('.ask')[1]!.click();
  tap(top(), '.keep');
  assert.ok(doc.activeElement === top().querySelectorAll<FakeElement>('.ask')[1], 'the second save’s Remove');
}
