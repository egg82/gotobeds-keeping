// What cannot be read says so with the shop's down line: the grimoire, the calendar's waits, and a tap on a work card
// whose table will not load, at the counter or in the back room.
import assert from 'node:assert/strict';
import type { PlaceView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { chooseSave } from '../../src/counter/load';
import { CalendarSheet } from '../../src/counter/sheet';
import { CounterState } from '../../src/counter/state';
import { DOWN_LINE } from '../../src/counter/talk/play';
import { GrimoireSheet } from '../../src/grimoire/sheet';
import { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, settle, stubObserver, tap } from '../dom';
import bryony from '../counter/fixtures/bryony_state.json';
import named from '../opening/fixtures/named_result.json';
import night from '../backroom/fixtures/night_at_wat.json';

stubObserver();
(globalThis as { MutationObserver?: unknown }).MutationObserver = class { observe(): void {} };
(globalThis as { getComputedStyle?: unknown }).getComputedStyle = () => ({ getPropertyValue: () => '' }); // the back room measures its pegs

function shop() {
  const doc = new FakeDocument();
  (globalThis as { document?: unknown }).document = doc; // a sheet's exit lets go of the page's own document
  const root = new FakeElement('main', doc);
  return { stack: new StateStack(asDom(root)), top: () => root.kids.at(-1) as FakeElement };
}

/** Every read is refused with a 503 but those `answered` names by the end of their path. */
function down(answered: Record<string, unknown> = {}): void {
  globalThis.fetch = (async (url: string) => {
    const hit = Object.entries(answered).find(([end]) => url.endsWith(end));
    return { ok: hit !== undefined, status: hit === undefined ? 503 : 200, json: async () => structuredClone(hit?.[1] ?? {}) };
  }) as unknown as typeof fetch; // answers only what the page reads -- not a whole Response
}

const said = async (layer: FakeElement): Promise<boolean> => {
  await settle();
  await settle();
  return layer.text.includes(DOWN_LINE);
};

down();
{
  const { stack, top } = shop();
  stack.push(new GrimoireSheet(stack, 1));
  assert.ok(await said(top()), 'the grimoire says the shop is closed');
}
{
  const { stack, top } = shop();
  stack.push(new CalendarSheet(stack, counterFrom(bryony as never), () => {})); // the captured state -- read as the page reads it
  assert.ok(await said(top()), 'the calendar says the shop is closed');
  assert.equal(top().querySelector('.cal'), null, 'and leaves no placeholder week');
}

const place = (commands: number): PlaceView => ({ after: commands, said: [], passed: [], index: 99, pages: false, note: null, screens: [] });
for (const [where, state, go] of [
  ['the counter', named.state, ['[data-action="look_into_it"]']],
  ['the back room', night, ['[data-action="to_back_room"]', '[data-action="open_work"]']],
] as const) {
  down({ '/state': state, '/place': { ...place(state.commands), walk: null } });
  const { stack, top } = shop();
  chooseSave(1);
  stack.push(new CounterState(stack, () => ({ covers: true, enter() {}, exit() {} })));
  await settle();
  for (const control of go) {
    assert.ok(!(await said(top())), `${where}: nothing said before the tap`);
    if (top().querySelector(control) === null) console.log(top().all().filter((e) => e.tag === 'button').map((e) => `${e.dataset['action']}:${e.text}`));
    tap(top(), control);
  }
  assert.ok(await said(top()), `${where}: a card whose table will not load says so`);
}
