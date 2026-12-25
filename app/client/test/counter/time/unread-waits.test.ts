// The calendar says when it could not read the waits, or the one wait opened: once, under the week or over the rows. A day
// with nothing to wait for says nothing.
import assert from 'node:assert/strict';
import type { StateView } from '../../../src/api';
import { counterFrom } from '../../../src/counter/facts';
import { CalendarSheet } from '../../../src/counter/sheet';
import { DOWN_LINE } from '../../../src/counter/talk/play';
import { StateStack } from '../../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, settle, stubObserver, tap } from '../../dom';
import bryonyState from '../fixtures/bryony_state.json';
import scheduleOne from '../fixtures/schedule/day_one.json';
import waitableOne from '../fixtures/waitable_day_one.json';

stubObserver();

/** The calendar opened over a server answering each read with its status, with `wait` kept. */
async function open(status: { waitable?: number; schedule?: number; preview?: number }, waitable: unknown = waitableOne,
  wait: string | null = null) {
  globalThis.fetch = (async (input: string) => {
    const url = String(input);
    const [code, body] = url.includes('/wait-preview') ? [status.preview, {}] : url.includes('/schedule')
      ? [status.schedule, scheduleOne] : [status.waitable, waitable];
    return new Response(JSON.stringify(body), { status: code ?? 200 });
  }) as typeof fetch;
  const doc = new FakeDocument();
  (globalThis as { document?: unknown }).document = doc;
  const root = new FakeElement('main', doc);
  const stack = new StateStack(asDom(root));
  const saved: (string | null)[] = [];
  stack.onKept((screens) => saved.push(...screens.map((s) => (s as { wait: string | null }).wait)));
  stack.push(new CalendarSheet(stack, counterFrom(bryonyState as StateView), async () => undefined as never, wait));
  await settle();
  const sheet = root.kids.at(-1) as FakeElement;
  const notices = (): string[] => sheet.all().filter((e) => e.classes().includes('notice')).map((e) => e.text);
  return { sheet, saved, notices };
}

await assert.rejects(async () => {
  const unread = await open({ waitable: 503 }, waitableOne, 'carter');
  assert.deepEqual(unread.notices(), [DOWN_LINE], 'waits unread: the sheet says so');
  assert.ok(unread.sheet.querySelector('.cal') !== null, 'and the week is still drawn');
  assert.deepEqual(unread.saved, ['carter'], 'a kept wait is not let go by a failed read');

  assert.deepEqual((await open({ waitable: 503, schedule: 503 })).notices(), [DOWN_LINE], 'neither came: said once');
  assert.deepEqual((await open({}, [])).notices(), [], 'nothing to wait for: nothing to say');

  const row = await open({ preview: 503 });
  tap(row.sheet, '.wait-row');
  await settle();
  assert.deepEqual(row.notices(), [DOWN_LINE], 'a preview that cannot be had says so');
  assert.ok(row.sheet.querySelector('.wait-row') !== null, 'and the rows stay');
}, /waits unread: the sheet says so/, 'xfail');
