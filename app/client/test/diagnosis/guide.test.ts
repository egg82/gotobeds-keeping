// The guided first: the script follows the shipped case's table, exactly one action is allowed at each step, and the
// request's phrases light through `points_at`, from real API output (fixtures captured from the running api).
import assert from 'node:assert/strict';
import type { CaseView, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { allows, type Ui } from '../../src/diagnosis/draw/control';
import { currentStep, lights, pieceKey, type Action, type Piece } from '../../src/diagnosis/guide/engine';
import { scriptFor } from '../../src/diagnosis/guide';
import { caseOf } from '../../src/diagnosis/visit';
import { complete, EMPTY_PLAN, pencil, pickCondition, pickRemedy, readingOf, type Plan } from '../../src/diagnosis/reading';
import bryonyState from '../counter/fixtures/bryony_state.json';
import { drawSurface } from '../../src/diagnosis/draw/surface';
import { FakeDocument, type FakeElement } from '../dom';
import walkScene from '../counter/fixtures/walk_scene.json';
import served from './fixtures/case_bryony.json';

const table = served as CaseView;
const visit = counterFrom(bryonyState as StateView).visit!;
const script = scriptFor('bryony_gran_tired')!;
assert.ok(script !== null && script.steps.length > 0, 'the day-one case has a guide');
assert.equal(visit.guided, true);
assert.equal(visit.case, 'bryony_gran_tired');
assert.equal(scriptFor('a_case_with_no_guide'), null, 'a guided visit with no script is worked unguided');

// The script names only pieces and actions the table has.
const features = new Set(table.features.map((f) => f.id));
const conditions = new Set(table.conditions.map((c) => c.id));
const remedies = new Set(table.remedies.map((r) => r.id));
const known = (p: Piece) => ({ feature: features, condition: conditions, remedy: remedies })[p.kind].has(p.id);
for (const step of script.steps) {
  assert.ok(step.lights.every(known), `lights name real pieces: ${step.do}`);
  const a = step.act;
  if (a.kind === 'mark') assert.ok(features.has(a.feature));
  if (a.kind === 'condition') assert.ok(conditions.has(a.id));
  if (a.kind === 'remedy') assert.ok(remedies.has(a.id));
}
assert.ok(visit.lines.every((l) => l.spans.every((s) => s.points_at.every((p) => known(p as Piece)))), 'the request points only at pieces the table has');

// Every possible action on the table.
const everyAction: Action[] = [
  ...table.features.flatMap((f): Action[] => [{ kind: 'mark', feature: f.id, mark: 'yes' }, { kind: 'mark', feature: f.id, mark: 'no' }]),
  ...table.conditions.map((c): Action => ({ kind: 'condition', id: c.id })),
  ...table.remedies.map((r): Action => ({ kind: 'remedy', id: r.id })),
  { kind: 'commit' },
];
const uiFor = (plan: Plan, guided: boolean, locked = false): Ui => ({
  table, plan, reading: readingOf(table, plan.marks), step: guided ? currentStep(script, plan) : null, guided, locked, act: () => undefined,
});
const allowedNow = (ui: Ui) => everyAction.filter((a) => allows(ui, a));

// Play the script: at each step exactly one action is allowed, and doing it moves to the next step.
let plan = EMPTY_PLAN;
const apply = (p: Plan, a: Action): Plan =>
  a.kind === 'mark' ? pencil(p, a.feature, a.mark) : a.kind === 'condition' ? pickCondition(p, a.id) : a.kind === 'remedy' ? pickRemedy(p, a.id) : p;
for (const [i, step] of script.steps.entries()) {
  assert.equal(currentStep(script, plan), step, `step ${i} is current`);
  const allowed = allowedNow(uiFor(plan, true));
  assert.deepEqual(allowed, [step.act], `step ${i}: only the glowing action is allowed`);
  plan = apply(plan, step.act);
}
assert.ok(complete(plan));
assert.deepEqual(readingOf(table, plan.marks).surviving, [plan.condition], 'the marks leave the named condition standing');
assert.ok(table.remedies.find((r) => r.id === plan.remedy)?.treats.includes(plan.condition!), 'the grimoire lists the remedy for it');
assert.equal(currentStep(script, plan)?.act.kind, 'commit', 'only the commit is left');
assert.deepEqual(allowedNow(uiFor(plan, false, true)), [], 'once committed nothing acts but the way back');

// Committed, the surface ends on the one line and the one control that goes back: nothing else acts, and nothing restates the steps.
const doc = new FakeDocument();
const left: string[] = [];
const ended = drawSurface(doc as unknown as Document, uiFor(plan, false, true), visit, script, true, { back: () => left.push('back'), done: () => left.push('done') }) as unknown as FakeElement;
const buttons = ended.all().filter((e) => e.tag === 'button' && e.attrs['aria-disabled'] === undefined);
assert.deepEqual(buttons.map((b) => b.text), ['Back to the counter'], 'one control, and it is the way back');
buttons[0]!.click();
assert.deepEqual(left, ['done']);
const closing = ended.querySelector<FakeElement>('.dx-guide.done')!;
assert.deepEqual(closing.all().map((e) => e.tag), ['p', 'button'], 'the line, then the control: no list, nothing between');
assert.equal(closing.querySelector<FakeElement>('.now')!.text, script.done);
assert.equal(ended.querySelector('.why'), null, 'no restatement of the steps');

// Unguided: everything is allowed except a commit with nothing to commit.
assert.equal(allows(uiFor(EMPTY_PLAN, false), { kind: 'commit' }), false);
assert.equal(allowedNow(uiFor(EMPTY_PLAN, false)).length, everyAction.length - 1);
assert.equal(allows(uiFor(plan, false), { kind: 'commit' }), true);

// Phrases light through `points_at`: the yawn at step one (with its cue), Gran's opinions at step two, none after.
const spans = visit.lines.flatMap((l) => l.spans);
const litAt = (i: number) => spans.filter((s) => lights(script.steps[i] ?? null, s.points_at as Piece[])).map((s) => s.text);
assert.deepEqual(litAt(0), ['yawns behind her hand']);
assert.deepEqual(spans.find((s) => s.text === 'yawns behind her hand')?.cue, 'yawn');
assert.deepEqual(litAt(1), ['still got an opinion on everything']);
assert.deepEqual(litAt(2), [], 'no phrase points at the condition that stands: the table says what the request did not');
assert.equal(lights(null, [{ kind: 'feature', id: 'bryony_yawning' }]), false);
assert.equal(pieceKey({ kind: 'feature', id: 'a' }), 'feature:a');

// A walk-through scene or a trade has no case to open.
assert.equal(caseOf(visit), 'bryony_gran_tired');
assert.equal(caseOf(counterFrom(walkScene as StateView).visit), null);
assert.equal(caseOf(null), null);
