// A name typed in the ledger and not yet signed (`opening/draft.ts`): kept per save in the browser's storage, cleared
// when emptied, and an empty field when storage is missing or refuses.
import assert from 'node:assert/strict';
import { ledgerDraft } from '../../src/counter/opening/draft';

const items = new Map<string, string>();
const storage: Storage = {
  get length() { return items.size; },
  key: (i: number) => [...items.keys()][i] ?? null,
  clear: () => items.clear(),
  getItem: (k: string) => items.get(k) ?? null,
  setItem: (k: string, v: string) => { items.set(k, v); },
  removeItem: (k: string) => { items.delete(k); },
};

const one = ledgerDraft(1, () => storage);
assert.equal(one.read(), '');
one.write('Ysolde');
assert.equal(ledgerDraft(1, () => storage).read(), 'Ysolde', 'a reload reads it back');
assert.equal(ledgerDraft(2, () => storage).read(), '', 'another save has its own');
one.write('');
assert.deepEqual([...items.keys()], [], 'signing empties it, and nothing is left behind');

const refusing = ledgerDraft(1, () => { throw new Error('storage refused'); });
refusing.write('Ysolde');
assert.equal(refusing.read(), '', 'storage that refuses gives an empty field and raises nothing');
