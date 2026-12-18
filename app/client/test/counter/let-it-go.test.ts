// What the let-it-go confirm says, from the API's `let_go` field, and that a wall note offers it only when the API does.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { noteOf } from '../../src/counter/talk/ledger';
import { letItGoLines, letItGoTitle } from '../../src/counter/time/let-it-go';
import { labelOf } from '../../src/actions/vocabulary';
import keeping from './fixtures/state_commission_due_today.json';

const promised = { visit: 'v', first: 'Bryony', view: { promise_broken: true, ordinary_customer: false, ring: null, promise: null, no_second_chance: null } };
assert.equal(letItGoTitle(promised), "Let Bryony's commission go?");
assert.deepEqual(letItGoLines(promised), ['You promised Bryony this work. Letting it go breaks that promise, the same as missing its day, and Bryony will trust you less.']);

const calling = { visit: 'v', first: 'Wat', view: { promise_broken: true, ordinary_customer: false, ring: "The mare's browband", promise: { kind: 'calling' as const, phrase: "calling back the mare's browband" }, no_second_chance: { id: 'wat', name: 'Wat Fenner', called: 'Wat', portrait: null } } };
assert.equal(letItGoLines(calling)[0], "You promised Wat this work: calling back the mare's browband. Letting it go breaks that promise, the same as missing its day, and Wat will trust you less.");
assert.deepEqual(letItGoLines(calling).slice(1), ["The mare's browband goes back to Wat, and you can't call it back later.", "Wat won't offer to show you the calling again."]);

const stay = { visit: 'v', first: 'Wat', view: { promise_broken: false, ordinary_customer: false, ring: "The mare's browband", promise: null, no_second_chance: { id: 'wat', name: 'Wat Fenner', called: 'Wat', portrait: null } } };
assert.equal(letItGoTitle(stay), "Let the mare's browband go?");
assert.deepEqual(letItGoLines(stay), ["Wat's commission has already lapsed, so this costs nothing more.", "The mare's browband goes back to Wat, and you can't call it back later.", "Wat won't offer to show you the calling again."]);

const pool = { visit: 'v', first: 'Amos', view: { promise_broken: false, ordinary_customer: true, ring: null, promise: null, no_second_chance: null } };
assert.equal(letItGoTitle(pool), 'Let Amos go without it?');
assert.deepEqual(letItGoLines(pool), ["Amos will have to do without it. That's the only cost."]);

assert.equal(labelOf('let_it_go', { who: 'Bryony' }), 'Let Bryony go without it');
for (const action of ['let_it_go', 'let_go_without', 'let_want_go'] as const) assert.equal(labelOf(action, { who: 'Nan' }), 'Let Nan go without it', `${action} words the let-go from the one function`);
assert.equal(labelOf('let_it_go_sheet'), 'Yes, let it go');
assert.equal(labelOf('keep_it'), 'Keep it');

const entry = (keeping as StateView).ledger[0]!;
assert.equal(noteOf({ ...entry, let_go: null }).letGo, null);
assert.deepEqual(noteOf({ ...entry, let_go: { promise_broken: true, ordinary_customer: false, ring: null, promise: null, no_second_chance: null } }).letGo?.view, { promise_broken: true, ordinary_customer: false, ring: null, promise: null, no_second_chance: null });
