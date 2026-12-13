// What a command comes to, against a fetch that answers as the API did (captured bodies in test/counter/fixtures).
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { DOWN_LINE, FAILED_LINE, FULL_DAY_LINE, play } from '../../src/counter/talk/play';
import bryonyState from './fixtures/bryony_state.json';
import servedTonic from './fixtures/served_tonic.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';
import { repliesOf } from '../../src/counter/talk/place';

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
const sent = serving(json(servedTonic));
const played = await play(bryony, 'serve', { visit: 'bryony_gran_tired', condition: 'gran_tired', remedy: 'tonic' }, sent.fetcher);
assert.deepEqual(sent.calls, [`POST /api/saves/${bryony.saveId}/commands {"after":0,"kind":"serve","payload":{"visit":"bryony_gran_tired","condition":"gran_tired","remedy":"tonic"}}`]);
assert.equal(played.kind, 'moved');
if (played.kind === 'moved') {
  assert.equal(played.counter.visit?.beat, 'sleep_tea_label', "Ebba's label comes straight after Bryony");
  assert.equal(played.counter.commands, (servedTonic as CommandResult).state.commands);
  assert.deepEqual(repliesOf(played.place).map((r) => r.line.id), ['bryony_takes_tonic', 'bryony_goes_served']);
  assert.deepEqual(repliesOf(played.place).map((r) => r.people[0]?.id), ['bryony', 'bryony'], 'her exit is drawn with her');
}

// A command sent after another has landed names the newer log length.
const wilf = counterFrom((wilfAfterNext as CommandResult).state);
const later = serving(json(wilfAfterNext));
await play(wilf, 'next', {}, later.fetcher);
assert.ok(later.calls[0]?.includes(`"after":${wilf.commands}`) && wilf.commands > 0);

// 409 stale: the state is reloaded and drawn, quietly: the counter changing is the feedback.
const stale = serving(json({ error: 'stale' }, 409), json((wilfAfterNext as CommandResult).state));
const reloaded = await play(bryony, 'next', {}, stale.fetcher);
assert.deepEqual(stale.calls.map((c) => c.split(' ').slice(0, 2).join(' ')), [`POST /api/saves/${bryony.saveId}/commands`, `GET /api/saves/${bryony.saveId}/state`, `GET /api/saves/${bryony.saveId}/place`]);
assert.equal(reloaded.kind, 'moved');
if (reloaded.kind === 'moved') {
  assert.equal(reloaded.counter.visit?.beat, 'wilf_eels', 'the page now draws the log as it really is');
  assert.deepEqual(repliesOf(reloaded.place), []);
}
const staleDown = serving(json({ error: 'stale' }, 409), json({ error: 'x' }, 503));
assert.deepEqual(await play(bryony, 'next', {}, staleDown.fetcher), { kind: 'held', message: DOWN_LINE }, 'a stale answer whose reload fails keeps what is drawn');

// 422: nothing moves and nothing is said (the control that sent it shakes), whatever the code, even one the page never saw.
for (const code of ['slot_closed', 'not_enough_hours', 'not_here', 'nothing_here', 'something_new']) {
  const refused = await play(wilf, 'trade', { visit: 'wilf_eels' }, serving(json({ error: code }, 422)).fetcher);
  assert.deepEqual(refused, { kind: 'held', message: null });
}
const garbled = await play(wilf, 'next', {}, serving(new Response('<html>', { status: 422 })).fetcher);
assert.deepEqual(garbled, { kind: 'held', message: null });

// 429 `too_many_commands`: nothing moves, and the shop says why and that the game is kept. Any other 429 is down.
const limited = await play(wilf, 'next', {}, serving(json({ error: 'too_many_commands' }, 429)).fetcher);
assert.deepEqual(limited, { kind: 'held', message: FULL_DAY_LINE });
assert.deepEqual(await play(wilf, 'next', {}, serving(json({ error: 'rate_limited' }, 429)).fetcher), { kind: 'held', message: DOWN_LINE });

// Unreachable, or an answer that is none of the above: the page stays as it is and says the shop is closed.
const offline: typeof fetch = async () => { throw new TypeError('offline'); };
assert.deepEqual(await play(wilf, 'next', {}, offline), { kind: 'held', message: DOWN_LINE });
// a 500 is the server failing the command: said as a fault, never as the calm closed state or a refusal; a 503
// `save_unavailable` is the shop being closed for now
assert.deepEqual(await play(wilf, 'next', {}, serving(json({ error: 'server_error' }, 500)).fetcher), { kind: 'held', message: FAILED_LINE });
assert.equal(FAILED_LINE, "That didn't go through. Try again in a moment.");
assert.deepEqual(await play(wilf, 'next', {}, serving(json({ error: 'save_unavailable' }, 503)).fetcher), { kind: 'held', message: DOWN_LINE });
assert.deepEqual(await play(wilf, 'next', {}, serving(json({ error: 'not_found' }, 404)).fetcher), { kind: 'held', message: DOWN_LINE });
