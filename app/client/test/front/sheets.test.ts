// The front sheets over the lane (the saves board, the other-device tag, settings): one tap is one command, and what a
// sheet shows is what its next command does.
import assert from 'node:assert/strict';
import type { SaveList } from '../../src/api';
import { DeviceSheet } from '../../src/front/device';
import { SavesSheet } from '../../src/front/saves';
import { SettingsSheet } from '../../src/front/settings';
import { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, holdFetch, settle, stubObserver, tap } from '../dom';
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

// Join moves what was shown: an edited code takes the preview with it, whether it has arrived or is still on its way.
{
  const { doc, stack, top } = lane();
  const server = holdFetch();
  stack.push(new DeviceSheet(stack, false, null, () => {}, () => {}));
  await server.answer(200, { account: false });
  await server.answer(200, { saves: [], max_saves: 5 });
  const found = { same_account: false, here: [], there: [] };
  const type = (code: string): FakeElement => {
    (top().querySelector<FakeElement>('.codein') as FakeElement).focus();
    (top().querySelector<FakeElement>('.codein') as FakeElement).input(code);
    return top().querySelector<FakeElement>('.codein') as FakeElement;
  };
  const check = (): void => (top().querySelector<FakeElement>('.lane-row') as FakeElement).submit();

  type('AAAA-BBBB');
  check();
  await server.answer(200, found);
  assert.ok(top().querySelector('.join') !== null, 'the preview offers Join');
  const field = type('CCCC-DDDD');
  assert.equal(top().querySelector('.join'), null, 'an edited code has no preview to join');
  assert.deepEqual([doc.activeElement === field, field.value], [true, 'CCCC-DDDD']);

  check();
  type('EEEE-FFFF');
  await server.answer(200, found);
  assert.equal(top().querySelector('.join'), null, 'a preview for a code since edited is not shown');

  type(' EEEE-FFFF ');
  check();
  await server.answer(200, found);
  const bodies: string[] = [];
  const held = globalThis.fetch;
  globalThis.fetch = ((url: string, init: RequestInit) => { bodies.push(String(init.body)); return held(url, init); }) as typeof fetch;
  tap(top(), '.join');
  globalThis.fetch = held;
  assert.deepEqual(bodies, ['{"code":"EEEE-FFFF"}'], 'the code looked up is the code sent');
  server.restore();
}

// "Introduce the shop" pressed twice inside one round trip: one turn at a time, and the save ends where the switch does.
{
  const { stack, top } = lane();
  const server = holdFetch();
  stack.push(new SettingsSheet(stack, () => {}, 1));
  await server.answer(200, { introductions: { on: true } });
  tap(top(), '.set-introduce-off');
  tap(top(), '.set-introduce-on');
  await settle();
  assert.equal(server.asked.length, 2, 'the second turn waits for the first');
  await server.answer(200, { commands: 0, introductions: { on: true } });
  await server.answer(200);
  await server.answer(200, { commands: 1, introductions: { on: false } });
  assert.deepEqual(server.asked.slice(1).map((url) => url.split('/').at(-1)), ['state', 'commands', 'state', 'commands']);
  server.restore();
}
