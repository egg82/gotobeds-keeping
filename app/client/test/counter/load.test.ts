import assert from 'node:assert/strict';
import type { SaveInfo } from '../../src/api';
import { chooseSave, loadCounter, newestSave, openShop } from '../../src/counter/load';

const save = (id: number, updated: string): SaveInfo => ({ save_id: id, created_at: '2026-11-01T00:00:00Z', updated_at: updated, commands: 0, number: id, summary: null });
assert.equal(newestSave([]), undefined);
assert.equal(newestSave([save(1, '2026-11-02T00:00:00Z'), save(2, '2026-11-03T00:00:00Z'), save(3, '2026-11-01T00:00:00Z')])?.save_id, 2);

// Instants, not text: a zero fraction, an offset, and the repeated autumn hour all order by when they happened.
assert.equal(newestSave([save(1, '2026-12-01T12:00:05Z'), save(2, '2026-12-01T12:00:05.300000Z')])?.save_id, 2);
assert.equal(newestSave([save(1, '2026-12-01T12:00:05.300000Z'), save(2, '2026-12-01T12:00:05Z')])?.save_id, 1);
assert.equal(newestSave([save(1, '2026-10-25T01:30:00.5+01:00'), save(2, '2026-10-25T01:10:00.2Z')])?.save_id, 2);
assert.equal(newestSave([save(1, '2026-12-01T10:00:00+02:00'), save(2, '2026-12-01T09:00:00Z')])?.save_id, 2);

const STATE = {
  save_id: 2, commands: 0, day: 0, month: 2, day_of_month: 2, weekday: 'monday', feast: null, village_names: [],
  moon: null, slot: 'night', slot_closed: true, hours_left: 0, costs: { memories_spent: 0, sleep_band: 0, blank_line: null },
  end_lands: { slot: 'morning', past_next: false }, route_prompt: null,
};
const json = (body: unknown, status = 200): Response => new Response(JSON.stringify(body), { status });
const serving = (routes: Record<string, Response>): typeof fetch => async (input, init) => {
  const key = `${init?.method ?? 'GET'} ${String(input)}`;
  const found = routes[key];
  if (found === undefined) throw new Error(`unexpected call ${key}`);
  return found.clone();
};

const played = await loadCounter(serving({
  'GET /api/saves': json({ saves: [save(1, '2026-11-02T00:00:00Z'), save(2, '2026-11-03T00:00:00Z')], max_saves: 3 }),
  'GET /api/saves/2/state': json(STATE),
}));
assert.equal(played.kind, 'counter');
if (played.kind === 'counter') assert.equal(played.counter.slot.closed, true);

assert.deepEqual(await loadCounter(serving({ 'GET /api/saves': json({ saves: [], max_saves: 3 }) })), { kind: 'no-save' });
assert.deepEqual(await loadCounter(serving({ 'GET /api/saves': json({ error: 'x' }, 503) })), { kind: 'closed' });
const down: typeof fetch = async () => { throw new TypeError('offline'); };
assert.deepEqual(await loadCounter(down), { kind: 'closed' });
assert.deepEqual(await loadCounter(serving({
  'GET /api/saves': json({ saves: [save(2, '2026-11-03T00:00:00Z')], max_saves: 3 }),
  'GET /api/saves/2/state': json({ error: 'gone' }, 404),
})), { kind: 'closed' }, 'a save whose state will not load is not drawn as an empty counter');
assert.deepEqual(await loadCounter(serving({
  'GET /api/saves': json({ saves: [save(2, '2026-11-03T00:00:00Z')], max_saves: 3 }),
  'GET /api/saves/2/state': json({ error: 'save_refused' }, 503),
})), { kind: 'refused' }, 'a save whose log no longer replays says so, never the closed shop and never a new game');
assert.deepEqual(await loadCounter(serving({
  'GET /api/saves': json({ saves: [save(2, '2026-11-03T00:00:00Z')], max_saves: 3 }),
  'GET /api/saves/2/state': json({ error: 'save_unavailable' }, 503),
})), { kind: 'closed' }, 'control: another 503 is still the closed shop');
chooseSave(2);
assert.deepEqual(await loadCounter(serving({ 'GET /api/saves/2/state': json({ error: 'gone' }, 404) })), { kind: 'closed' }, 'a chosen save deleted elsewhere is not drawn as an empty counter');
chooseSave(null);

const opened = await openShop(serving({
  'POST /api/saves': json(save(2, '2026-11-03T00:00:00Z'), 201),
  'GET /api/saves/2/state': json(STATE),
}));
assert.equal(opened.kind, 'counter');
assert.deepEqual(await openShop(serving({ 'POST /api/saves': json({ error: 'rate_limited' }, 429) })), { kind: 'closed' });
