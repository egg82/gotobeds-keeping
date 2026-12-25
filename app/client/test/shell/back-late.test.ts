// Reads and answers that come back late around the back room. The place read on walking out does not wipe what a later
// command said, and a back-room command answered after the player walked out is shown, or says why it failed, at the
// counter.
import assert from 'node:assert/strict';
import type { CommandResult, PlaceView } from '../../src/api';
import { chooseSave } from '../../src/counter/load';
import { CounterState } from '../../src/counter/state';
import { FAILED_LINE } from '../../src/counter/talk/play';
import { StateStack } from '../../src/shell/stack';
import { asDom, FakeDocument, FakeElement, settle, stubObserver, tap } from '../dom';
import endAfternoon from '../counter/fixtures/end_slot_preview_afternoon.json';
import kitJson from '../backroom/fixtures/night_slack_kit.json';
import kitCordJson from '../backroom/fixtures/kit_cord.json';
import renewedJson from '../backroom/fixtures/renewed_kit.json';

stubObserver();
(globalThis as { MutationObserver?: unknown }).MutationObserver = class { observe(): void {} };
(globalThis as { getComputedStyle?: unknown }).getComputedStyle = () => ({ getPropertyValue: () => '' }); // the back room measures its pegs

const place: PlaceView = { after: kitJson.commands, said: [], passed: [], index: 0, pages: false, note: null, screens: [] };
const renewed = renewedJson as unknown as CommandResult; // a captured answer -- the JSON's strings are wider than the type's
const said = renewed.said[0]!.spans.map((s) => s.text).join('');

/** The page on a night's counter. A read or command named in `held` is answered only when released. */
async function open(command: number = 200) {
  const held: { commands?: boolean; place?: boolean } = {};
  const waiting: (() => void)[] = [];
  globalThis.fetch = (async (url: string, init?: RequestInit) => {
    const reply = (s: number, body: unknown) => ({ ok: s < 300, status: s, json: async () => structuredClone(body) });
    const later = async (kind: 'commands' | 'place', answer: unknown) => {
      if (held[kind] === true) await new Promise<void>((done) => waiting.push(done));
      return answer;
    };
    if (url.endsWith('/commands')) return later('commands', reply(command, command === 200 ? renewed : { error: 'x' }));
    if (url.endsWith('/state')) return reply(200, kitJson);
    if (url.endsWith('/end-slot-preview')) return reply(200, { ...endAfternoon, lets_go: false });
    if (url.endsWith('/cord')) return reply(200, kitCordJson);
    if (url.endsWith('/achievements')) return reply(200, { jars: [] });
    return init?.body === undefined ? later('place', reply(200, { ...place, walk: null })) : reply(204, {});
  }) as unknown as typeof fetch; // answers only what the page reads -- not a whole Response
  const doc = new FakeDocument();
  const root = new FakeElement('main', doc);
  (globalThis as { document?: unknown }).document = doc; // a sheet's exit lets go of the page's own document
  const stack = new StateStack(asDom(root));
  chooseSave(1);
  stack.push(new CounterState(stack, () => ({ covers: true, enter() {}, exit() {} })));
  const top = (): FakeElement => root.kids.at(-1) as FakeElement;
  const wait = async (): Promise<void> => { await settle(); await settle(); };
  const press = async (action: string): Promise<void> => { tap(top(), `[data-action="${action}"]`); await wait(); };
  const release = async (): Promise<void> => { waiting.shift()!(); await wait(); };
  await wait();
  await press('to_back_room');
  return { doc, stack, top, press, release, held };
}

// The place read on walking out is still on its way when the next command is played.
await assert.rejects(async () => {
  const page = await open();
  page.held.place = true;
  await page.press('to_counter');
  await page.press('end_slot');
  assert.ok(page.top().text.includes(said), 'the command is played and said');
  await page.release();
  assert.ok(page.top().text.includes(said), 'the late reading leaves what was said');
}, /the late reading leaves what was said/, 'xfail');

// A tie still unanswered when the player walks to the counter.
for (const [status, line, what] of [[200, said, 'what was said'], [500, FAILED_LINE, 'why it failed']] as const) {
  await assert.rejects(async () => {
    const page = await open(status);
    await page.press('renew_slip');
    page.held.commands = true;
    await page.press('tie_again');
    page.doc.press('Escape');
    await page.press('to_counter');
    assert.equal(page.stack.depth, 1, 'at the counter');
    await page.release();
    assert.ok(page.top().text.includes(line), `the counter shows ${what}`);
  }, /the counter shows/, 'xfail');
}
