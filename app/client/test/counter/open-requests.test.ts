// Entering the counter from the title reads the chosen save's state and nothing else: the title already listed the saves.
import assert from 'node:assert/strict';
import { chooseSave, loadCounter } from '../../src/counter/load';
import bryony from './fixtures/bryony_state.json';
import { serving } from '../front/replay';

const calls: string[] = [];
const routes = serving({ 'GET /api/saves/2/state': { status: 200, body: { ...bryony, save_id: 2 } } });
const recording: typeof fetch = async (input, init) => {
  calls.push(`${init?.method ?? 'GET'} ${String(input)}`);
  return routes(input, init);
};

// xfail (strict): the wanted count is one request; today the saves list is fetched too, so this must throw.
await assert.rejects(async () => {
  chooseSave(2);
  const loaded = await loadCounter(recording);
  assert.equal(loaded.kind, 'counter');
  assert.deepEqual(calls, ['GET /api/saves/2/state']);
});
