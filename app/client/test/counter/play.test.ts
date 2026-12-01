// What a command comes to, against a fetch that answers as the API did (captured bodies in test/counter/fixtures).
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { play } from '../../src/counter/talk/play';
import { DOWN_LINE, refusalLine, STALE_LINE } from '../../src/counter/talk/refusals';
import bryonyState from './fixtures/bryony_state.json';
import sleepTea from './fixtures/served_sleep_tea.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';

const bryony = counterFrom(bryonyState as StateView);
const json = (body: unknown, status = 200): Response => new Response(JSON.stringify(body), { status });

function serving(commands: Response, state?: Response): { fetcher: typeof fetch; calls: string[] } {
  const calls: string[] = [];
  const fetcher: typeof fetch = async (input, init) => {
    calls.push(`${init?.method ?? 'GET'} ${String(input)} ${typeof init?.body === 'string' ? init.body : ''}`.trim());
    if (init?.method === 'POST') return commands.clone();
    if (state === undefined) throw new Error('unexpected GET');
    return state.clone();
  };
  return { fetcher, calls };
}

// Played: the body names the log length the page saw; the counter is the state that came back; the reply is kept, drawn
// with the visitor who was at the counter.
const sent = serving(json(sleepTea));
const played = await play(bryony, 'serve', { visit: 'bryony_gran_tired', condition: 'bryony_sleepless', remedy: 'sleep_tea' }, sent.fetcher);
assert.deepEqual(sent.calls, [`POST /api/saves/${bryony.saveId}/commands {"after":0,"kind":"serve","payload":{"visit":"bryony_gran_tired","condition":"bryony_sleepless","remedy":"sleep_tea"}}`]);
assert.equal(played.kind, 'moved');
if (played.kind === 'moved') {
  assert.equal(played.counter.visit?.beat, 'wilf_eels');
  assert.equal(played.counter.commands, (sleepTea as CommandResult).state.commands);
  assert.deepEqual(played.replies.map((r) => r.line.id), ['bryony_takes_sleep_tea']);
  assert.equal(played.replies[0]?.people[0]?.id, 'bryony');
  assert.equal(played.message, null);
}

// A command sent after another has landed names the newer log length.
const wilf = counterFrom((wilfAfterNext as CommandResult).state);
const later = serving(json(wilfAfterNext));
await play(wilf, 'next', {}, later.fetcher);
assert.ok(later.calls[0]?.includes(`"after":${wilf.commands}`) && wilf.commands > 0);

// 409 stale: the state is reloaded, drawn, and the player is told once.
const stale = serving(json({ error: 'stale' }, 409), json((wilfAfterNext as CommandResult).state));
const reloaded = await play(bryony, 'next', {}, stale.fetcher);
assert.deepEqual(stale.calls.map((c) => c.split(' ').slice(0, 2).join(' ')), [`POST /api/saves/${bryony.saveId}/commands`, `GET /api/saves/${bryony.saveId}/state`]);
assert.equal(reloaded.kind, 'moved');
if (reloaded.kind === 'moved') {
  assert.equal(reloaded.counter.visit?.beat, 'wilf_eels', 'the page now draws the log as it really is');
  assert.equal(reloaded.message, STALE_LINE);
  assert.deepEqual(reloaded.replies, []);
}
const staleDown = serving(json({ error: 'stale' }, 409), json({ error: 'x' }, 503));
assert.deepEqual(await play(bryony, 'next', {}, staleDown.fetcher), { kind: 'held', message: DOWN_LINE }, 'a stale answer whose reload fails keeps what is drawn');

// 422: nothing moves; the shop says a plain line, never the code.
for (const code of ['slot_closed', 'not_enough_hours', 'not_here', 'nothing_here', 'something_new']) {
  const refused = await play(wilf, 'trade', { visit: 'wilf_eels' }, serving(json({ error: code }, 422)).fetcher);
  assert.deepEqual(refused, { kind: 'held', message: refusalLine(code) });
  assert.ok(!refusalLine(code).includes('_'), `${code} is never shown raw`);
}
assert.notEqual(refusalLine('slot_closed'), refusalLine('not_enough_hours'));
assert.equal(refusalLine('something_new'), refusalLine('another_new_one'), 'an unknown code gets the one generic line');
const garbled = await play(wilf, 'next', {}, serving(new Response('<html>', { status: 422 })).fetcher);
assert.equal(garbled.kind, 'held');

// Unreachable, or an answer that is none of the above: the page stays as it is and says the shop is closed.
const offline: typeof fetch = async () => { throw new TypeError('offline'); };
assert.deepEqual(await play(wilf, 'next', {}, offline), { kind: 'held', message: DOWN_LINE });
assert.deepEqual(await play(wilf, 'next', {}, serving(json({ error: 'save_unavailable' }, 503)).fetcher), { kind: 'held', message: DOWN_LINE });
assert.deepEqual(await play(wilf, 'next', {}, serving(json({ error: 'not_found' }, 404)).fetcher), { kind: 'held', message: DOWN_LINE });
