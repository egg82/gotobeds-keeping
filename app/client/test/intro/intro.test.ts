// Introducing the shop on the page: every step in content points at a control the vocabulary has (or the wall's notes),
// a greyed control keeps its name with "not yet introduced" and stays a live button, and its tap introduces it before it
// does what it always does.
import assert from 'node:assert/strict';
import type { IntroductionsView } from '../../src/api';
import { ACTIONS, actionButton, labelOf } from '../../src/actions/vocabulary';
import { mark, NOT_YET, stepOn, viaIntro, WALL } from '../../src/intro/intro';
import steps from '../../../gotobeds_app/content/data/front/introductions.json';
import { asDoc, asDom, asFake, FakeDocument } from '../dom';

function unknownTargets(list: { points_at: string }[]): string[] {
  return list.map((s) => s.points_at).filter((p) => p !== WALL && !(p in ACTIONS));
}

assert.ok(steps.steps.length > 0);
assert.deepEqual(unknownTargets(steps.steps), []);
assert.deepEqual(unknownTargets([...steps.steps, { points_at: 'open_cupboard' }]), ['open_cupboard'], 'a target the vocabulary lacks is caught');

const calendar = { id: 'calendar', points_at: 'open_calendar', line: 'The calendar.' };
const intros: IntroductionsView = { on: true, step: null, greyed: [calendar] };
const doc = new FakeDocument();
const button = asFake(mark(actionButton(asDoc(doc), 'open_calendar', {}, 'obj', () => undefined), intros, 'open_calendar'));
assert.ok(button.classList.contains('greyed') && !button.classList.contains('target'));
assert.equal(button.attrs['aria-label'], `${labelOf('open_calendar')}, ${NOT_YET}`);
assert.equal(button.attrs['aria-disabled'], undefined, 'a greyed control is still live');

const end = asFake(mark(actionButton(asDoc(doc), 'end_slot', { slot: 'Morning' }, 'obj', () => undefined), { ...intros, greyed: [{ ...calendar, points_at: 'end_slot' }] }, 'end_slot'));
assert.equal(end.attrs['aria-label'], `End morning, ${NOT_YET}`, 'the name keeps its fill');

const order: string[] = [];
const introduce = (id: string, line: string | null, then: () => void) => { order.push(`${id}:${line ?? '-'}`); then(); };
viaIntro(intros, 'open_calendar', () => order.push('opened'), introduce)?.(asDom(button));
assert.deepEqual(order, ['calendar:The calendar.', 'opened'], 'a greyed tap says its line, then opens');
order.length = 0;
const lit: IntroductionsView = { on: true, step: calendar, greyed: [calendar] };
viaIntro(lit, 'open_calendar', () => order.push('opened'), introduce)?.(asDom(button));
assert.deepEqual(order, ['calendar:-', 'opened'], "the step's own control: its line is already on screen");
assert.equal(viaIntro(intros, 'open_calendar', null, introduce), null, 'inert stays inert');
const opened = () => undefined;
assert.equal(viaIntro({ on: false, step: null, greyed: [] }, 'open_calendar', opened, introduce), opened, 'nothing to introduce: the tap is as it was');

assert.equal(stepOn(lit, ['stay_up']), null, 'a step for another screen is not drawn here');
assert.equal(stepOn(lit, ['open_calendar'])?.id, 'calendar');
