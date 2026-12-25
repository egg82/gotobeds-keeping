// What the calendar sheet tells the save's place: opening it is told once, by the push, and after that only a change of the
// wait whose costs are open.
import assert from 'node:assert/strict';
import type { StateView } from '../../../src/api';
import { counterFrom } from '../../../src/counter/facts';
import { CalendarSheet } from '../../../src/counter/sheet';
import { StateStack } from '../../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, settle, stubObserver } from '../../dom';
import bryonyState from '../fixtures/bryony_state.json';
import scheduleOne from '../fixtures/schedule/day_one.json';
import waitableOne from '../fixtures/waitable_day_one.json';
import previewCarter from '../fixtures/wait_preview_carter.json';

stubObserver();
globalThis.fetch = (async (input: string) => {
  const url = String(input);
  const body = url.includes('/wait-preview') ? previewCarter : url.includes('/schedule') ? scheduleOne : waitableOne;
  return new Response(JSON.stringify(body), { status: 200 });
}) as typeof fetch;

/** The calendar opened with `wait` kept, and the wait each save of the place names from then on. */
async function open(wait: string | null) {
  const doc = new FakeDocument();
  (globalThis as { document?: unknown }).document = doc;
  const root = new FakeElement('main', doc);
  const stack = new StateStack(asDom(root));
  const saved: (string | null)[] = [];
  stack.onKept((screens) => saved.push(...screens.map((s) => (s as { wait: string | null }).wait)));
  stack.push(new CalendarSheet(stack, counterFrom(bryonyState as StateView), async () => undefined as never, wait));
  await settle();
  const tap = async (label: string) => {
    root.all().find((e) => e.clickers.length > 0 && e.text.includes(label))!.click();
    await settle();
  };
  return { saved, tap };
}

const fresh = await open(null);
assert.deepEqual(fresh.saved, [null], 'opening saves once');
await fresh.tap('The carter');
assert.deepEqual(fresh.saved, [null, 'carter'], 'a wait opened is saved');
await fresh.tap('Back');
assert.deepEqual(fresh.saved, [null, 'carter', null], 'and its closing');

assert.deepEqual((await open('carter')).saved, ['carter'], 'a kept wait reopened saves once');
assert.deepEqual((await open('long_gone')).saved, ['long_gone', null], 'a kept wait no longer offered is let go');
