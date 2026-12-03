// A patron's terms for night work, from real API output: once Wat's renewal is promised he stays at the counter, the
// promise is not read twice, his terms are the choices with what each brings in, and taking one sends a `terms` command
// whose answer he says and the wall remembers.
import assert from 'node:assert/strict';
import type { CommandResult, LineView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { choiceSpecs } from '../../src/counter/talk/choices';
import { noteOf } from '../../src/counter/talk/ledger';
import { talkFor } from '../../src/counter/talk/talk';
import { letGoLines } from '../../src/counter/time/letgo';
import askedJson from './fixtures/wat_terms_asked.json';
import takenJson from './fixtures/wat_terms_taken.json';

const asked = askedJson as CommandResult;
const taken = takenJson as CommandResult;
const visit = counterFrom(asked.state).visit!;

assert.equal(visit.beat, 'wat_kit_renewal', 'Wat stays at the counter while his terms are asked');
assert.equal(visit.picks, null);
const reply = (line: LineView) => ({ line, people: visit.who });
assert.deepEqual(talkFor(visit, asked.said.map(reply)).items.map((i) => i.line.id), ['wat_leaves_ring'],
  'the promise is read once, as the reply');
assert.deepEqual(talkFor(visit, []).items.map((i) => i.line.id), ['wat_leaves_ring'], 'and again after a reload');

assert.deepEqual(choiceSpecs(visit).map((s) => s.command), [
  { kind: 'terms', payload: { visit: 'wat_kit_renewal', term: 'wat_chestnuts' } },
  { kind: 'terms', payload: { visit: 'wat_kit_renewal', term: 'wat_spirits' } },
  { kind: 'terms', payload: { visit: 'wat_kit_renewal', term: 'wat_nothing' } },
], 'each term is a choice, and nothing else is offered');

const [chestnuts, spirits, nothing] = visit.terms!;
assert.deepEqual(chestnuts!.brings.map((h) => [h.name, h.held_now, h.held_after]), [['Horse chestnuts', 0, 2]],
  'a rarity says what it brings into stock');
assert.deepEqual([spirits!.kind, spirits!.page, nothing!.kind], ['secret', 'Spirits', 'nothing'], 'a secret names its page');

const wat = asked.state.ledger.find((e) => e.visit === 'wat_kit_renewal')!;
assert.deepEqual(noteOf(wat).terms, [], 'the wall does not offer what the counter offers');

assert.equal(taken.said[0]?.id, 'wat_pays_chestnuts', 'he answers what was asked');
assert.ok(taken.said.length === 2 && taken.said[1]!.id === 'wat_kit_renewal_goes_promised', 'then he goes in his own manner, the work left with you');
assert.notEqual(taken.state.counter?.beat, 'wat_kit_renewal', 'and goes');
assert.ok(taken.state.counter === null || taken.state.counter.serve_hours > 0, 'only the morning\'s ordinary customers come after him');
assert.equal(noteOf(taken.state.ledger.find((e) => e.visit === 'wat_kit_renewal')!).asked,
  'Owes you 2 Horse chestnuts');

const preview = { ahead: [{ beat: 'wat_kit_renewal', kind: 'diagnosis', effect: 'asks_nothing', who: visit.who, due: null, takes: [] }],
  wants: [], hours_unspent: 0, next_slot: 'afternoon', lapses: [], gives_way: [], skipped: [], line: null } as never;
assert.deepEqual(letGoLines(preview), ['Wat Fenner leaves, and you have asked nothing for the work.']);
