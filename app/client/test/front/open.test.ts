// The save the counter opens: the one the title or the shelf chose, else the newest.
import assert from 'node:assert/strict';
import { chooseSave, loadCounter } from '../../src/counter/load';
import bryony from '../counter/fixtures/bryony_state.json';
import savesThree from './fixtures/saves_three.json';
import { serving } from './replay';

const state = { status: 200, body: bryony };
const routes = {
  'GET /api/saves': savesThree,
  'GET /api/saves/1/state': { ...state, body: { ...bryony, save_id: 1 } },
  'GET /api/saves/2/state': { ...state, body: { ...bryony, save_id: 2 } },
  'GET /api/saves/3/state': { ...state, body: { ...bryony, save_id: 3 } },
};
const fetcher = serving(routes);
const opened = async (): Promise<number | null> => {
  const loaded = await loadCounter(fetcher);
  return loaded.kind === 'counter' ? loaded.counter.saveId : null;
};

assert.equal(await opened(), 3, 'nothing chosen opens the newest');
chooseSave(2);
assert.equal(await opened(), 2, 'a chosen save opens');
chooseSave(99);
assert.equal(await loadCounter(serving({ 'GET /api/saves/99/state': { status: 404, body: { error: 'gone' } } })).then((l) => l.kind), 'closed', 'a save that is gone is not drawn');
chooseSave(null);
assert.equal(await opened(), 3);
