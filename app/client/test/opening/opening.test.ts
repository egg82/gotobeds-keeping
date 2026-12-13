// The opening: a fresh save carries it and asks for the player's name, signing sends the name command as the save's
// first, and the signed save still carries the opening's lines, which are read after signing; the first visitor then
// comes with their account-book page.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom, needsName } from '../../src/counter/facts';
import { nameRefusal } from '../../src/counter/opening/book';
import { play } from '../../src/counter/talk/play';
import bryonyState from '../counter/fixtures/bryony_state.json';
import namedResult from './fixtures/named_result.json';

const fresh = counterFrom(bryonyState as StateView);
assert.equal(needsName(fresh), true, 'a save with no commands and no name asks for one');
assert.deepEqual(fresh.you.genders, ['she', 'he', 'they']);
assert.equal(fresh.you.name_max, 24);
assert.ok(fresh.opening !== null, 'a fresh save carries the opening');
assert.equal(fresh.opening.lines.length, 5);
assert.deepEqual(fresh.opening.lines.map((l) => l.backdrop), ['counter', 'counter', 'window', 'counter', 'counter'], 'each line names its picture');
assert.deepEqual(fresh.opening.unwritten, ['9 March.', '10 March.', '11 March.']);
assert.equal(fresh.opening.lines[fresh.opening.news_from]?.id, 'opening_labels', 'the news shows from the labels line');
assert.ok(fresh.opening.lines.every((l) => l.speaker.kind === 'shop'), 'the opening is in the shop voice');
assert.ok(fresh.opening.ebba.length > 0 && fresh.opening.label !== null);
assert.equal(fresh.opening.skippable, false, "the browser's first save cannot skip it");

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
  assert.deepEqual(step.counter.opening?.lines, fresh.opening?.lines, 'the lines read after signing are still served');
  assert.deepEqual(step.counter.visit?.lines.slice(0, 2).map((l) => l.id), ['bryony_arrives', 'bryony_greets'],
    'the first visitor arrives and greets you before she asks for anything');
}
assert.equal(namedResult.state.commands, 1, 'naming is the first command');

const refused = await play(fresh, 'name', { name: '', gender: 'she' }, async () => new Response(JSON.stringify({ error: 'bad_name' }), { status: 422 }));
assert.deepEqual(refused, { kind: 'held', message: null }, 'a refusal that names nothing allowed changes nothing and says nothing');

const marks = ['spaces', 'apostrophes', 'hyphens', 'full stops'];
const bad = await play(fresh, 'name', { name: 'Ebba & Co', gender: 'she' },
  async () => new Response(JSON.stringify({ error: 'bad_name', line: null, allows: marks }), { status: 422 }));
assert.deepEqual(bad, { kind: 'held', message: null, refusal: { code: 'bad_name', allows: marks } }, 'a refused name carries the code and what the rules allow');

assert.equal(nameRefusal(bad), 'Use letters, with spaces, apostrophes, hyphens or full stops between them.');
assert.equal(nameRefusal({ kind: 'held', message: null, refusal: { code: 'bad_name', allows: ['spaces', 'underscores'] } }),
  'Use letters, with spaces or underscores between them.', 'the line is built from what the server sent');
assert.equal(nameRefusal({ kind: 'held', message: null, refusal: { code: 'bad_name', allows: ['spaces'] } }), 'Use letters, with spaces between them.');
assert.equal(nameRefusal(refused), null, 'a refusal with no allowed marks shows no line');
assert.equal(nameRefusal({ kind: 'held', message: null, refusal: { code: 'not_at_start', allows: marks } }), null, 'only a bad name shows it');
