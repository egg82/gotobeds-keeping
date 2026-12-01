// A commit that fizzles comes back as a refusal the surface answers with a shake and no words, and a played one is read
// at the counter: from the api's captured bodies (fixtures; the played reply is the counter's served_sleep_tea).
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { postCommand } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { settle } from '../../src/counter/talk/play';
import bryonyState from '../counter/fixtures/bryony_state.json';
import sleepTea from '../counter/fixtures/served_sleep_tea.json';
import fizzled from './fixtures/serve_fizzled.json';

const bryony = counterFrom(bryonyState as StateView);
const answering = (body: unknown, status: number): typeof fetch => async () => new Response(JSON.stringify(body), { status });
const payload = { visit: 'bryony_gran_tired', condition: 'gran_tired', remedy: 'cordial' };

const refused = await postCommand(bryony.saveId, 0, 'serve', payload, answering(fizzled, 422));
assert.deepEqual(refused, { kind: 'refused', code: 'fizzled' });
const held = await settle(bryony, refused);
assert.deepEqual(held, { kind: 'held', message: null }, 'a fizzle changes nothing and says nothing');

const played = await settle(bryony, { kind: 'played', result: sleepTea as CommandResult });
assert.equal(played.kind, 'moved');
if (played.kind === 'moved') assert.equal(played.replies[0]?.line.id, 'bryony_takes_sleep_tea', 'her reply is read first at the counter');
