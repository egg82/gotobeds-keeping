// What the let-it-go confirm says, from the API's `let_go` field, and that a wall note offers it only when the API does.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { noteOf } from '../../src/counter/talk/ledger';
import { letItGoLines, letItGoTitle } from '../../src/counter/time/let-it-go';
import { labelOf } from '../../src/actions/vocabulary';
import keeping from './fixtures/state_commission_due_today.json';

const promised = { visit: 'v', first: 'Bryony', view: { promise_broken: true, ring: null } };
assert.equal(letItGoTitle(promised), "Let Bryony's commission go?");
assert.deepEqual(letItGoLines(promised), ['You promised Bryony this work. Letting it go counts as a promise broken, as if its day had passed, and Bryony will trust you less.']);

const calling = { visit: 'v', first: 'Wat', view: { promise_broken: true, ring: "The mare's browband" } };
assert.deepEqual(letItGoLines(calling).slice(1), ["The mare's browband goes back to Wat, and you can't call it back later."]);

const stay = { visit: 'v', first: 'Wat', view: { promise_broken: false, ring: "The mare's browband" } };
assert.equal(letItGoTitle(stay), "Let the mare's browband go?");
assert.deepEqual(letItGoLines(stay), ["Wat's commission has already lapsed, so this costs nothing more.", "The mare's browband goes back to Wat, and you can't call it back later."]);

assert.equal(labelOf('let_it_go'), 'Let it go');
assert.equal(labelOf('let_it_go_sheet'), 'Yes, let it go');
assert.equal(labelOf('keep_it'), 'Keep it');

const entry = (keeping as StateView).ledger[0]!;
assert.equal(noteOf({ ...entry, let_go: null }).letGo, null);
assert.deepEqual(noteOf({ ...entry, let_go: { promise_broken: true, ring: null } }).letGo?.view, { promise_broken: true, ring: null });
