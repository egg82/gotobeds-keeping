// Passing time: what ending a slot lets go, which waits the calendar may offer, what each shows before it is committed,
// and what days passing look like once it is. Every body is captured API output (test/counter/fixtures).
import assert from 'node:assert/strict';
import type { CommandResult, StateView, WaitPreviewView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { play } from '../../src/counter/talk/play';
import { letGoLines } from '../../src/counter/time/letgo';
import { SHOP_LINES, shopLine } from '../../src/counter/time/passed';
import { lapseText, loadOptions, passText } from '../../src/counter/time/waits';
import bryonyState from './fixtures/bryony_state.json';
import dueToday from './fixtures/state_commission_due_today.json';
import emptyCounter from './fixtures/empty_counter.json';
import endSlot from './fixtures/end_slot_result.json';
import nightEmpty from './fixtures/night_empty_counter.json';
import previewCarter from './fixtures/wait_preview_carter.json';
import previewLapse from './fixtures/wait_preview_lapse.json';
import refusedPlayed from './fixtures/wait_refused_played_day.json';
import waitCarter from './fixtures/wait_for_carter_result.json';
import waitLapse from './fixtures/wait_for_lapse_result.json';
import walkScene from './fixtures/walk_scene.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const json = (body: unknown, status = 200): Response => new Response(JSON.stringify(body), { status });
const counterOf = (state: unknown) => counterFrom(state as StateView);

// Ending a slot says what it lets go, by the beat's kind, and the hours it leaves unspent; the night also says the day ends.
assert.deepEqual(letGoLines(counterOf(bryonyState)), ['Bryony Teale leaves. The case goes to the wall as a commission.', '4 hours go unspent.']);
assert.deepEqual(letGoLines(counterOf((wilfAfterNext as CommandResult).state)), ['Wilf Saberton leaves, and the trade goes with them.', '4 hours go unspent.']);
assert.equal(letGoLines(counterOf(walkScene))[0], 'The scene with Bryony Teale goes unread.');
assert.deepEqual(letGoLines(counterOf((emptyCounter as CommandResult).state)), ['No one is at the counter.', '4 hours go unspent.']);
assert.deepEqual(letGoLines(counterOf(nightEmpty)), ['No one is at the counter.', '6 hours go unspent.', 'The day ends and the next begins.']);
const spent = counterOf({ ...(bryonyState as StateView), hours_left: 0 });
assert.deepEqual(letGoLines(spent), ['Bryony Teale leaves. The case goes to the wall as a commission.'], 'no hours left, none said to go unspent');
assert.equal(letGoLines(counterOf({ ...(bryonyState as StateView), hours_left: 1 }))[1], '1 hour goes unspent.');

// The calendar offers a wait only when its preview came back: the carter's does, a refused one is out of reach.
const asked: string[] = [];
const fetcher: typeof fetch = async (input) => {
  const url = String(input);
  asked.push(url);
  return url.endsWith('target=carter') ? json(previewCarter) : json(refusedPlayed, 422);
};
const options = await loadOptions(7, fetcher);
assert.deepEqual(options.map((o) => [o.id, o.label, o.preview !== null]), [['carter', 'The carter', true], ['cobb', 'Cobb', false], ['chalk', 'The chalk', false]]);
assert.deepEqual(asked, ['/api/saves/7/wait-preview?target=carter', '/api/saves/7/wait-preview?target=cobb', '/api/saves/7/wait-preview?target=chalk']);
const unreachable: typeof fetch = async () => { throw new TypeError('offline'); };
assert.ok((await loadOptions(7, unreachable)).every((o) => o.preview === null), 'a preview that cannot be had is not offered');
assert.ok((await loadOptions(7, async () => json({ error: 'save_unavailable' }, 503))).every((o) => o.preview === null));

// The preview is drawn as it came: the days that pass by their dates, and what lapses with who and when.
assert.deepEqual(passText(previewCarter as WaitPreviewView), ['Monday 2 February']);
const lapse = previewLapse as WaitPreviewView;
assert.deepEqual(passText(lapse).slice(0, 2), ['Saturday 14 February', 'Sunday 15 February']);
assert.equal(passText(lapse).length, 7);
assert.deepEqual(lapseText(lapse, (dueToday as StateView).ledger), ['Bryony Teale · due Saturday 14 February']);
assert.deepEqual(lapseText(previewCarter as WaitPreviewView, []), [], 'nothing falls due, nothing is listed');
assert.deepEqual(lapseText(lapse, []), ['A commission · due Saturday 14 February'], 'a commission the ledger lost is still said to lapse');

// Committing a wait: the days it passed come back, to be shown; ending a slot passes none.
const sentWait = { calls: [] as string[] };
const waited = await play(counterOf(bryonyState), 'wait_for', { target: 'carter' }, async (input, init) => {
  sentWait.calls.push(`${String(input)} ${String(init?.body)}`);
  return json(waitCarter);
});
assert.equal(sentWait.calls[0], '/api/saves/4/commands {"after":0,"kind":"wait_for","payload":{"target":"carter"}}');
assert.ok(waited.kind === 'moved' && waited.passed.length === 1 && waited.counter.day.weekday === 'Tuesday');
const ended = await play(counterOf(bryonyState), 'end_slot', {}, async () => json(endSlot));
assert.ok(ended.kind === 'moved' && ended.passed.length === 0 && ended.counter.slot.id === 'afternoon');
const lapsed = await play(counterOf(dueToday), 'wait_for', { target: 'chalk' }, async () => json(waitLapse));
assert.ok(lapsed.kind === 'moved' && lapsed.passed.length === 7 && lapsed.counter.ledger.length === 0);
const stale = await play(counterOf(bryonyState), 'wait_for', { target: 'carter' }, async (_input, init) => (init?.method === 'POST' ? json({ error: 'stale' }, 409) : json((waitCarter as CommandResult).state)));
assert.ok(stale.kind === 'moved' && stale.passed.length === 0, 'a reload after a stale answer turns no pages');

// A wait the rules refuse when it is sent: nothing moves and nothing is said.
const refused = await play(counterOf(bryonyState), 'wait_for', { target: 'cobb' }, async () => json(refusedPlayed, 422));
assert.deepEqual(refused, { kind: 'held', message: null });

// The shop's line follows the count of days that passed.
assert.equal(shopLine((waitCarter as CommandResult).passed), SHOP_LINES.one);
assert.equal(shopLine((waitLapse as CommandResult).passed), SHOP_LINES.several);
assert.notEqual(SHOP_LINES.one, SHOP_LINES.several);
