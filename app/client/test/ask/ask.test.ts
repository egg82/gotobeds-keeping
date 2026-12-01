// Bryony asking to keep Gran, from real API output: the cut-in's two picks come before she finishes, each a `choose`
// command, and what each makes someone say.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { choiceSpecs } from '../../src/counter/talk/choices';
import askState from './fixtures/keep_gran_ask.json';
import bryonyAsked from './fixtures/keep_gran_bryony_asked.json';
import youAsked from './fixtures/keep_gran_you_asked.json';

const counter = counterFrom(askState as StateView);
const visit = counter.visit!;
assert.equal(visit.kind, 'ask');
assert.equal(visit.lines.at(-1)?.id, 'bryony_starts_asking', 'the picks come while she is still asking');

const specs = choiceSpecs(visit);
assert.deepEqual(specs.map((s) => s.label), ['Let her finish', 'Ask for it yourself', 'Turn it down']);
assert.deepEqual(specs.map((s) => s.command), [
  { kind: 'choose', payload: { visit: 'bryony_keep_gran', pick: 'bryony_asked' } },
  { kind: 'choose', payload: { visit: 'bryony_keep_gran', pick: 'you_asked' } },
  { kind: 'decline', payload: { visit: 'bryony_keep_gran' } },
], 'the two picks, then turning her down; no letting her go');

const said = (r: CommandResult): string[] => r.said.map((l) => l.id);
const herAsking = bryonyAsked as CommandResult;
const yours = youAsked as CommandResult;
assert.deepEqual(said(herAsking), ['bryony_asks_keep_gran', 'gran_button_cold'], 'her asking shows the cold hand');
assert.deepEqual(said(yours), ['you_ask_keep_gran', 'bryony_not_finished'], 'yours leaves her untouched');
for (const r of [herAsking, yours]) {
  assert.equal(r.meets, null);
  assert.deepEqual(r.state.ledger.map((e) => [e.visit, e.works]), [['bryony_keep_gran', 'gran']], 'either way Gran is owed a keeping');
  assert.deepEqual(r.state.night_work.map((w) => [w.ring, w.workable]), [['gran', false]], 'threaded at night, not now');
}

// A pick whose work owes more than one night says so on the button, from its `nights` field: the cost at acceptance.
const long = { ...visit, picks: visit.picks!.map((p, i) => (i === 0 ? { ...p, nights: 2 } : p)) };
assert.deepEqual(choiceSpecs(long).map((s) => s.label).slice(0, 2), ['Let her finish: about two nights', 'Ask for it yourself']);
