// A command the server failed on says so where the player is: on the sheet the control was pressed on, or in the back
// room for the room's own controls, with a line a screen reader is told. And a back room that could not be read still
// has its way back to the counter.
import assert from 'node:assert/strict';
import type { PlaceView } from '../../src/api';
import { chooseSave } from '../../src/counter/load';
import { CounterState } from '../../src/counter/state';
import { DOWN_LINE, FAILED_LINE, FULL_DAY_LINE } from '../../src/counter/talk/play';
import { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, settle, stubObserver, tap } from '../dom';
import endAfternoon from '../counter/fixtures/end_slot_preview_afternoon.json';
import endMorning from '../counter/fixtures/end_slot_preview_morning.json';
import kitJson from '../backroom/fixtures/night_slack_kit.json';
import kitCordJson from '../backroom/fixtures/kit_cord.json';

stubObserver();
(globalThis as { MutationObserver?: unknown }).MutationObserver = class { observe(): void {} };
(globalThis as { getComputedStyle?: unknown }).getComputedStyle = () => ({ getPropertyValue: () => '' }); // the back room measures its pegs

const place: PlaceView = { after: kitJson.commands, said: [], passed: [], index: 0, pages: false, note: null, screens: [] };

/** The page on a night's counter, over a server that answers every command with `status`. */
async function open(status: number, preview: unknown = endAfternoon, stateStatus = () => 200) {
  globalThis.fetch = (async (url: string, init?: RequestInit) => {
    const reply = (s: number, body: unknown) => ({ ok: s < 300, status: s, json: async () => structuredClone(body) });
    if (url.endsWith('/commands')) return reply(status, { error: status === 429 ? 'too_many_commands' : 'x' });
    if (url.endsWith('/state')) return reply(stateStatus(), kitJson);
    if (url.endsWith('/end-slot-preview')) return reply(200, preview);
    if (url.endsWith('/cord')) return reply(200, kitCordJson);
    if (url.endsWith('/achievements')) return reply(200, { jars: [] });
    return init?.body === undefined ? reply(200, { ...place, walk: null }) : reply(204, {});
  }) as unknown as typeof fetch; // answers only what the page reads -- not a whole Response
  const doc = new FakeDocument();
  const root = new FakeElement('main', doc);
  (globalThis as { document?: unknown }).document = doc; // a sheet's exit lets go of the page's own document
  const stack = new StateStack(asDom(root));
  chooseSave(1);
  stack.push(new CounterState(stack, () => ({ covers: true, enter() {}, exit() {} })));
  const top = (): FakeElement => root.kids.at(-1) as FakeElement;
  const press = async (action: string): Promise<void> => { tap(top(), `[data-action="${action}"]`); await settle(); await settle(); };
  await settle();
  return { doc, stack, top, press };
}

/** The alerts on the layer the player is looking at. */
const alerts = (layer: FakeElement): string[] => layer.all().filter((e) => e.attrs['role'] === 'alert').map((e) => e.text);

const answers: [number, string][] = [[500, FAILED_LINE], [429, FULL_DAY_LINE], [503, DOWN_LINE]];

// A sheet over the counter: End, asked first because it lets something go.
for (const [status, line] of answers) {
  const page = await open(status, endMorning);
  await page.press('end_slot');
  await page.press('end_slot_go');
  assert.equal(page.stack.depth, 2, `${status}: the sheet stays`);
  assert.deepEqual(alerts(page.top()), [line], `${status}: the sheet says so`);
  const foot = page.top().querySelector<FakeElement>('.wait-foot')!;
  assert.equal(foot.kids.map((k) => (k as FakeElement).tag).join(), 'p,button,button', `${status}: above both buttons, inside the sheet`);
  await page.press('end_slot_go');
  assert.deepEqual(alerts(page.top()), [line], `${status}: said once, however often pressed`);
}

// End pressed in the back room, where the counter is out of the page.
for (const [status, line] of answers) {
  const page = await open(status);
  await page.press('to_back_room');
  await page.press('end_slot');
  assert.equal(page.stack.depth, 2, `${status}: still in the back room`);
  assert.deepEqual(alerts(page.top()), [line], `${status}: the back room says so`);
}

// A ring's sheet, whose command the back room sends itself. A shop that cannot be reached shakes the control instead.
for (const [status, line] of answers.slice(0, 2)) {
  const page = await open(status);
  await page.press('to_back_room');
  await page.press('renew_slip');
  await page.press('tie_again');
  assert.equal(page.stack.depth, 3, `${status}: the sheet stays`);
  assert.deepEqual(alerts(page.top()), [line], `${status}: the ring's sheet says so`);
}

// A back room that could not be read.
{
  let status = 200;
  const page = await open(500, endAfternoon, () => status);
  status = 503;
  await page.press('to_back_room');
  assert.match(page.top().text, new RegExp(DOWN_LINE));
  await page.press('to_counter');
  assert.equal(page.stack.depth, 1, 'back at the counter');
}
