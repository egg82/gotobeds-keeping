// Signing the account book sends what is in the field to the server, an empty field too: the server decides a name, and
// its refusal is what puts the line under the field (#1100: an empty Sign once shook and said nothing). A sign that could
// not be played says why there too, and shakes nothing.
import assert from 'node:assert/strict';
import type { StateView, YouView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { drawBook } from '../../src/counter/opening/book';
import { OpeningState } from '../../src/counter/opening/opening';
import { DOWN_LINE, FAILED_LINE, FULL_DAY_LINE } from '../../src/counter/talk/play';
import { StateStack } from '../../src/shell/stack';
import { asDoc, asDom, asFake, FakeDocument, FakeElement, settle, stubObserver } from '../dom';
import bryonyState from '../counter/fixtures/bryony_state.json';

const you = { name: null, gender: null, genders: ['she', 'he', 'they'], name_max: 24 } as unknown as YouView; // the fields the form reads -- the fake view carries only those
const draft = { read: () => '', write: () => undefined };

function signed(typed: string): string[] {
  const sent: string[] = [];
  const book = asFake(drawBook(asDoc(new FakeDocument()), [], null, you, (name) => { sent.push(name); }, null, draft));
  const form = book.querySelector<FakeElement>('form')!;
  (form.querySelector<FakeElement>('input')! as unknown as { value: string }).value = typed; // the fake input keeps what is typed -- node has no DOM
  form.submit();
  return sent;
}

assert.deepEqual(signed('Ysolde'), ['Ysolde']);
assert.deepEqual(signed('  Ysolde '), ['Ysolde'], 'the field is trimmed before it is sent');
assert.deepEqual(signed(''), [''], 'an empty field is sent, and the server says why it is refused');
assert.deepEqual(signed('   '), [''], 'so is a blank one');

stubObserver();
const failures: [number | 'offline', string][] = [[500, FAILED_LINE], [429, FULL_DAY_LINE], [503, DOWN_LINE], ['offline', DOWN_LINE]];
for (const [status, line] of failures) {
  globalThis.fetch = (async () => {
    if (status === 'offline') throw new TypeError('offline');
    return new Response(JSON.stringify({ error: status === 429 ? 'too_many_commands' : 'x' }), { status });
  }) as typeof fetch;
  const root = new FakeElement('main', new FakeDocument());
  const stack = new StateStack(asDom(root));
  stack.push(new OpeningState(stack, counterFrom(bryonyState as StateView), () => {}));
  const layer = root.kids.at(-1) as FakeElement;
  layer.querySelector<FakeElement>('form')!.submit();
  await settle();
  const alerts = layer.all().filter((e) => e.attrs['role'] === 'alert').map((e) => e.text);
  assert.deepEqual(alerts, [line], `${status}: signing says why it failed`);
  assert.equal(layer.querySelector('.refused'), null, `${status}: nothing was refused, so nothing shakes`);
}

// A name the server refuses says what a name may hold, on the page: a new player can go no further without it.
{
  globalThis.fetch = (async () => new Response(JSON.stringify({ error: 'bad_name', line: null, allows: ['spaces', 'hyphens'] }), { status: 422 })) as typeof fetch;
  const root = new FakeElement('main', new FakeDocument());
  const stack = new StateStack(asDom(root));
  stack.push(new OpeningState(stack, counterFrom(bryonyState as StateView), () => {}));
  (root.kids.at(-1) as FakeElement).querySelector<FakeElement>('form')!.submit();
  await settle();
  assert.equal((root.kids.at(-1) as FakeElement).querySelector<FakeElement>('.name-refused')?.text, 'Use letters, with spaces or hyphens between them.');
}
