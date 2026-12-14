// A smoke at the counter (the table's `everyday`): the forgetting surface laid over the counter by day, bound for the
// serve hour with the `daylight` command and no memory. Tables are the API's real answers for the two shipped smokes
// (fixtures/capture.py); the page state runs over a fake DOM and a stand-in server.
import assert from 'node:assert/strict';
import type { CounterView, ForgettingView, Outcome, StateView } from '../../src/api';
import { counterJob } from '../../src/forgetting/counter';
import { allows, currentStep, type Hand } from '../../src/forgetting/guide';
import { readingOf, type Plan } from '../../src/forgetting/reading';
import { ForgettingState, type Job } from '../../src/forgetting/state';
import { statusOf } from '../../src/forgetting/words';
import { StateStack } from '../../src/shell/stack';
import { FakeDocument, FakeElement, asDom, closingOf, serve, settle, stubObserver, tap } from '../dom';
import bellsJson from './fixtures/bells_sickroom.json';
import wilfJson from './fixtures/wilf_sickroom.json';
import firstJson from './fixtures/first.json';
import askJson from '../ask/fixtures/keep_gran_ask.json';

stubObserver();
const wilf = wilfJson as ForgettingView;
const bells = bellsJson as ForgettingView;
const NONE: Plan = { light: null, wet: null, cut: null };
const job = (visit: string, first: boolean): Job => ({ visit, forgetting: 'x', title: 'A bundle for smoking', who: 'Wilf Saberton', due: '',
  price: ['Takes 1 hour'], blanks: [], first });

function openOn(first: boolean, table: ForgettingView, visit: string, ...replies: { status: number; body?: unknown }[]) {
  const root = new FakeElement('main', new FakeDocument());
  const stack = new StateStack(asDom(root));
  const done: (Outcome | null)[] = [];
  const server = serve(...replies);
  stack.push(new ForgettingState(stack, { saveId: 7, commands: 3, job: job(visit, first), table }, (o) => done.push(o)));
  return { stack, done, server, layer: root.kids[0] as FakeElement };
}

// The words: no goal line, no verdict unguided; a guided First's verdict names the herbs by label.
{
  const hand = (table: ForgettingView, plan: Plan): Hand => ({ plan, reading: readingOf(table, plan), guided: false, locked: false, miss: null,
    memories: 0, step: null });
  assert.equal(statusOf(bells, readingOf(bells, { ...NONE, light: 'sage' }), false), null, 'an unguided smoke reads no verdict');
  assert.equal(statusOf(wilf, readingOf(wilf, { ...NONE, light: 'sage' }), true), 'Green rue would burn.');
  assert.equal(statusOf(wilf, readingOf(wilf, { light: 'sage', wet: 'rue', cut: null }), true), "When it's lit at home, this burns sage and rosemary and not green rue.");
  // Bound once something is lit, whatever the fire would do; nothing lit, nothing to bind.
  assert.ok(allows(bells, hand(bells, { ...NONE, light: 'sage' }), { kind: 'commit' }), 'a bundle that burns the rue is still offered');
  assert.ok(!allows(bells, hand(bells, NONE), { kind: 'commit' }));
  const first = hand(wilf, NONE);
  assert.equal(currentStep(wilf.guide, first.plan)?.do, 'Leave the loose end at the sage.');
}

// The guided First: over the counter, nothing but the lit step acts, then it binds with `daylight` and walks through.
{
  const { layer, stack, done, server } = openOn(true, wilf, 'wilf_smoke', { status: 200, body: { state: 'after' } });
  assert.ok(layer.querySelector('.th.counter-day') !== null && layer.querySelector('.th.hearth') === null);
  assert.equal(layer.querySelector<FakeElement>('[data-key="back"]')?.text, 'Back to the counter');
  assert.equal(layer.querySelector('.th-goal'), null);
  tap(layer, '[data-key="wet-rue"]');
  assert.match(layer.querySelector<FakeElement>('[data-key="wet-rue"]')?.className ?? '', /refused/, 'the lit step is the only one that acts');
  tap(layer, '[data-key="light-sage"]');
  tap(layer, '[data-key="wet-rue"]');
  assert.equal(layer.querySelector<FakeElement>('[data-key="commit"]')?.text, 'Bind the bundle');
  assert.equal(layer.querySelector('.memories'), null, 'a smoke costs no memory');
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.deepEqual(server.posted.map((p) => p.body), [{ after: 3, kind: 'daylight', payload: { visit: 'wilf_smoke', plan: ['sage', 'rue', ''] } }]);
  assert.equal(stack.depth, 1, 'the First waits on its walk-through');
  assert.deepEqual(closingOf(layer), { line: wilf.done, shape: ['p', 'button'], live: ['Back to the counter'] });
  tap(layer, '[data-key="leave"]');
  assert.equal(stack.depth, 0);
  assert.equal(done.length, 1);
  server.restore();
}

// An unguided smoke: no verdict, its bind never greyed, and a miss is the asker's line until the plan changes.
{
  const line = { id: 'lettice_smoke_miss', speaker: { kind: 'villager', id: 'lettice', name: 'Lettice Crane' }, mood: 'neutral',
    spans: [{ text: 'No. Do it again.', points_at: [], cue: null }] };
  const { layer, stack, server } = openOn(false, bells, 'lettice_smoke', { status: 422, body: { error: 'uncalled', line } },
    { status: 200, body: { state: 'after' } });
  assert.equal(layer.querySelector('.th-read .th-reading:not(.th-miss)'), null);
  tap(layer, '[data-key="light-sage"]');
  assert.equal(layer.querySelector<FakeElement>('[data-key="commit"]')?.attrs['aria-disabled'], undefined);
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.equal(layer.querySelector<FakeElement>('.th-miss')?.text, 'Lettice Crane: No. Do it again.');
  assert.equal(stack.depth, 1, 'a miss leaves the bundle up for another try');
  tap(layer, '[data-key="wet-rue"]');
  assert.equal(layer.querySelector('.th-miss'), null, 'the line goes once the plan changes');
  tap(layer, '[data-key="light-sage"]');
  tap(layer, '[data-key="light-myrtle"]');
  tap(layer, '[data-key="commit"]');
  await settle();
  assert.deepEqual(server.posted.map((p) => p.body), [
    { after: 3, kind: 'daylight', payload: { visit: 'lettice_smoke', plan: ['sage', '', ''] } },
    { after: 3, kind: 'daylight', payload: { visit: 'lettice_smoke', plan: ['myrtle', 'rue', ''] } }]);
  assert.equal(stack.depth, 0, 'an unguided smoke hands straight back to the counter');
  server.restore();
}

// The keeper never lights anything in the sickroom: the day surface shows no fire or char, a loose thread end at the herb
// the household will light and a curl of smoke on each herb that would burn; the night hearth keeps its fire and char.
// The check counts what is drawn, and a planted flame must turn it red.
function look(layer: FakeElement) {
  const count = (sel: string): number => layer.querySelectorAll(sel).length;
  const svgs = (name: string): number => layer.all().filter((e) => e.tag === 'svg' && e.attrs['class'] === name).length; // drawn with a class attribute
  return { fire: count('.fg-fire'), char: count('.fg-pad.char'), lit: count('.fg-pad.lit'), loose: svgs('fg-loose'), smoke: svgs('fg-smoke') };
}

function fireOrChar(shown: ReturnType<typeof look>): boolean {
  return shown.fire + shown.char + shown.lit > 0;
}

{
  const day = openOn(true, wilf, 'v');
  tap(day.layer, '[data-key="light-sage"]');
  tap(day.layer, '[data-key="wet-rue"]');
  const shown = look(day.layer);
  assert.deepEqual(shown, { fire: 0, char: 0, lit: 0, loose: 1, smoke: 2 }, 'a loose end on the sage, smoke on the sage and the rosemary');
  assert.ok(!fireOrChar(shown));
  assert.equal(day.layer.querySelector<FakeElement>('[data-key="light-sage"]')?.text, 'Loose end');
  assert.equal(day.layer.querySelector<FakeElement>('[data-key="wet-rue"]')?.text, 'Wet');
  const planted = { ...shown, fire: shown.fire + 1 };
  assert.ok(fireOrChar(planted), 'a flame planted on the day surface goes red');
  day.server.restore();

  const night = openOn(true, firstJson as ForgettingView, 'v');
  tap(night.layer, '[data-key="light-door"]');
  const dark = look(night.layer);
  assert.deepEqual(dark, { fire: 1, char: 1, lit: 1, loose: 0, smoke: 0 }, 'the night hearth is as it was: fire on the lit herb, char on the one it burns');
  assert.equal(night.layer.querySelector<FakeElement>('[data-key="light-door"]')?.text, 'Light');
  night.server.restore();
}

// A smoke pick's job is priced at the serve hour and the herb-bed plants the bundle binds, from the pick's `needs`.
{
  const need = { ingredient: { id: 'sage', name: 'Sage', icon: 'sage' }, count: 1, short: 0, sources: [] };
  const visit: CounterView = { ...(askJson as StateView).counter!, beat: 'wilf_sickroom', serve_hours: 1,
    picks: [{ pick: 'wilf_sickroom_bound', name: 'Bind the bundle', daylight: { kind: 'smoke', case: 'wilf_smoke', first: true }, blanks: null, needs: [need] }] };
  const priceOf = (v: CounterView): string[] => (counterJob(v)?.price ?? []).map((p) => (typeof p === 'string' ? p : p.say));
  assert.deepEqual(priceOf(visit), ['Takes 1 hour', 'Uses sage']);
  const lacking = { ...visit, picks: (visit.picks ?? []).map((p) => ({ ...p, needs: [{ ...need, short: 1 }] })) };
  assert.deepEqual(priceOf(lacking), ['Takes 1 hour', 'Needs sage'], 'a plant not held is priced as needed');
}
