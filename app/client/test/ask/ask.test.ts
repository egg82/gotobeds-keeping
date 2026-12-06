// Bryony asking to keep Gran, from real API output: the cut-in's two picks come before she finishes, each a `choose`
// command, and what each makes someone say.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { choiceSpecs, lookOffer } from '../../src/counter/talk/choices';
import { counterJob } from '../../src/bottle/counter';
import { counterJob as knotJob } from '../../src/threading/counter';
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

// An ask whose pick makes up an everyday bottle (the API's `bottle`): that pick opens the bottle over the counter as the
// primary offer, never a `choose`, and letting the visitor go stays, quiet; its job is priced at the serve hour.
{
  const errand = { ...visit, beat: 'wilf_bottle', declinable: false, serve_hours: 1,
    picks: [{ pick: 'wilf_step_made', name: 'Make up the charm', daylight: { kind: 'bottle', case: 'wilf_step' } }] };
  const opened: string[] = [];
  assert.deepEqual(lookOffer(errand, () => opened.push('bottle'))?.label, 'Make up the charm');
  assert.deepEqual(choiceSpecs(errand).map((s) => [s.command.kind, s.quiet]), [['next', true]]);
  const job = counterJob(errand, [{ ...counter.stock[0]!, id: 'salt', count: 2 }]);
  assert.deepEqual([job?.calling, job?.visit, job?.price.map((p) => (typeof p === 'string' ? p : p.say)), job?.held], [
    'wilf_step', 'wilf_bottle', ['Takes 1 hour'], { salt: 2 }]);
  assert.equal(counterJob(visit, counter.stock), null, 'a pick that owes night work makes no bottle job');
}

// An ask whose pick ties a knot (the API's `knot`): the same, with the threading surface's job, which ties it off with
// `daylight` for the serve hour; a bottle's job is not made for it, nor a knot's for a bottle.
{
  const errand = { ...visit, beat: 'wilf_knot', declinable: false, serve_hours: 1,
    picks: [{ pick: 'wilf_sprain_tied', name: 'Tie the thread round his ankle', daylight: { kind: 'knot', case: 'wilf_sprain' } }] };
  assert.deepEqual(lookOffer(errand, () => undefined)?.label, 'Tie the thread round his ankle');
  assert.deepEqual(choiceSpecs(errand).map((s) => [s.command.kind, s.quiet]), [['next', true]]);
  const job = knotJob(errand);
  assert.deepEqual([job?.threading, job?.tie, job?.price.map((p) => (typeof p === 'string' ? p : p.say))], [
    'wilf_sprain', { kind: 'daylight', visit: 'wilf_knot' }, ['Takes 1 hour']]);
  assert.equal(counterJob(errand, counter.stock), null, 'a knot is not a bottle');
  assert.equal(knotJob(visit), null, 'a pick that owes night work makes no knot job');
}
