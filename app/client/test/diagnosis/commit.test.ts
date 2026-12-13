// A commit that fizzles comes back as a refusal the counter says nothing to (the surface says why: fizzle.test.ts),
// and a played one is read at the counter: from the api's captured bodies (fixtures; the played reply is the counter's
// served_tonic).
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { postCommand } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { settle } from '../../src/counter/talk/play';
import { personOf, talkFor } from '../../src/counter/talk/talk';
import bryonyState from '../counter/fixtures/bryony_state.json';
import servedTonic from '../counter/fixtures/served_tonic.json';
import fizzled from './fixtures/serve_fizzled.json';
import promised from './fixtures/serve_promised.json';
import { repliesOf } from '../../src/counter/talk/place';

const bryony = counterFrom(bryonyState as StateView);
const answering = (body: unknown, status: number): typeof fetch => async () => new Response(JSON.stringify(body), { status });
const payload = { visit: 'bryony_gran_tired', condition: 'gran_tired', remedy: 'cordial' };

const refused = await postCommand(bryony.saveId, 0, 'serve', payload, answering(fizzled, 422));
assert.deepEqual(refused, { kind: 'refused', code: 'fizzled', line: null });
const held = await settle(bryony, refused);
assert.deepEqual(held, { kind: 'held', message: null }, 'a fizzle changes nothing and says nothing');

const played = await settle(bryony, { kind: 'played', result: servedTonic as CommandResult });
assert.equal(played.kind, 'moved');
if (played.kind === 'moved') assert.equal(repliesOf(played.place)[0]?.line.id, 'bryony_takes_tonic', 'her reply is read first at the counter');

// The guided puzzle's sleep tea is promised, not given: the serve comes back meeting nothing, with the promise (her
// surprise, the shopkeeper's answer, hers) and her exit read first at the counter, drawn with her, before Ebba's label;
// the tea stays owed on the wall.
const tea = promised as CommandResult;
assert.equal(tea.meets, null);
const promisedStep = await settle(bryony, { kind: 'played', result: tea });
assert.equal(promisedStep.kind, 'moved');
if (promisedStep.kind === 'moved') {
  const talk = talkFor(promisedStep.counter.visit, repliesOf(promisedStep.place));
  assert.deepEqual(talk.items.slice(0, 5).map((i) => i.line.id),
    ['bryony_promised_sleep_tea', 'you_tell_bryony_tea', 'bryony_caught_out', 'bryony_goes_owed', 'sleep_tea_label']);
  assert.equal(personOf(talk.items[0]!)?.id, 'bryony');
  assert.equal(personOf(talk.items[3]!)?.id, 'bryony', 'her exit is drawn with her');
  assert.equal(promisedStep.counter.visit?.beat, 'sleep_tea_label', "Ebba's label comes straight after her");
  assert.deepEqual(promisedStep.counter.ledger.map((e) => [e.visit, e.owes?.id, e.set_aside, e.asidable]), [['bryony_gran_tired', 'sleep_tea', false, false]]);
}
