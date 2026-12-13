// Signing the account book sends what is in the field to the server, an empty field too: the server decides a name, and
// its refusal is what puts the line under the field (#1100: an empty Sign once shook and said nothing).
import assert from 'node:assert/strict';
import type { YouView } from '../../src/api';
import { drawBook } from '../../src/counter/opening/book';
import { asDoc, asFake, FakeDocument, type FakeElement } from '../dom';

const you = { name: null, gender: null, genders: ['she', 'he', 'they'], name_max: 24 } as unknown as YouView; // the fields the form reads
const draft = { read: () => '', write: () => undefined };

function signed(typed: string): string[] {
  const sent: string[] = [];
  const book = asFake(drawBook(asDoc(new FakeDocument()), [], null, you, (name) => { sent.push(name); }, null, draft));
  const form = book.querySelector<FakeElement>('form')!;
  (form.querySelector<FakeElement>('input')! as unknown as { value: string }).value = typed; // the fake input keeps what is typed
  form.submit();
  return sent;
}

assert.deepEqual(signed('Ysolde'), ['Ysolde']);
assert.deepEqual(signed('  Ysolde '), ['Ysolde'], 'the field is trimmed before it is sent');
assert.throws(() => assert.deepEqual(signed(''), ['']), 'xfail #1100: an empty field is never sent, so nothing says why');
assert.throws(() => assert.deepEqual(signed('   '), ['']), 'xfail #1100: a blank field is never sent, so nothing says why');
