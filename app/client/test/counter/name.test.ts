// The naming step: a fresh save asks for it, a named one does not, and the name command is sent as the save's first.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom, needsName } from '../../src/counter/facts';
import { play } from '../../src/counter/talk/play';
import bryonyState from './fixtures/bryony_state.json';
import namedResult from './fixtures/named_result.json';

const fresh = counterFrom(bryonyState as StateView);
assert.equal(needsName(fresh), true, 'a save with no commands and no name asks for one');
assert.deepEqual(fresh.you.genders, ['she', 'he', 'they']);
assert.equal(fresh.you.name_max, 24);

const calls: string[] = [];
const fetcher: typeof fetch = async (input, init) => {
  calls.push(`${init?.method} ${String(input)} ${String(init?.body)}`);
  return new Response(JSON.stringify(namedResult), { status: 200 });
};
const step = await play(fresh, 'name', { name: 'Ysolde', gender: 'she' }, fetcher);
assert.deepEqual(calls, [`POST /api/saves/${fresh.saveId}/commands {"after":0,"kind":"name","payload":{"name":"Ysolde","gender":"she"}}`]);
assert.equal(step.kind, 'moved');
if (step.kind === 'moved') {
  assert.equal(step.counter.you.name, 'Ysolde');
  assert.equal(step.counter.you.gender, 'she');
  assert.equal(needsName(step.counter), false, 'a named save is not asked again');
}
assert.equal((namedResult as unknown as CommandResult).state.commands, 1);

const refused = await play(fresh, 'name', { name: '', gender: 'she' }, async () => new Response(JSON.stringify({ error: 'bad_name' }), { status: 422 }));
assert.deepEqual(refused, { kind: 'held', message: null }, 'a refused name changes nothing and says nothing');
