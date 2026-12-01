// The releasing surface, drawn whole from the hand: the keeping's name and the goal, the ring as pencilled, the guide or
// the rules, each subject against the goal with the sleep pencilled so far, and at the foot what unthreading costs
// ("You'll sleep through tomorrow morning", and who comes later for it) beside the control that does it. The mock-up's
// "Unthreading Maud's keeping".
import { el, inert } from '../../counter/dom';
import type { Job } from '../state';
import { goalOf, statusOf, subjectLines } from '../words';
import { control, type Ui } from './control';
import { drawRing } from './ring';

export interface Leave {
  /** Leave without unthreading (the pencilled plan is dropped). */
  back(): void;
  /** Back to the room after a releasing walked through. */
  done(): void;
}

function pips(doc: Document, total: number, on: number, className: string): HTMLElement {
  const row = el(doc, 'span', `pips ${className}`);
  row.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < total; i++) row.append(el(doc, 'i', i < on ? 'on' : ''));
  return row;
}

function guideBox(doc: Document, ui: Ui, walking: boolean, done: () => void): HTMLElement {
  if (walking) {
    const go = el(doc, 'button', 'obj target leave', 'Back to the back room');
    go.type = 'button';
    go.dataset['key'] = 'leave';
    go.addEventListener('click', done);
    return el(doc, 'div', 'th-guide walk', el(doc, 'ul', 'why', ...ui.table.walk.map((w) => el(doc, 'li', '', w))), go);
  }
  if (ui.hand.guided) {
    const steps = ui.table.guide;
    const step = ui.hand.step;
    const box = el(doc, 'div', 'th-guide', el(doc, 'p', 'now', step?.do ?? ''), el(doc, 'p', 'reason', step?.why ?? ''),
      pips(doc, steps.length, step === null ? steps.length : steps.indexOf(step), 'steps'));
    box.setAttribute('role', 'status');
    return box;
  }
  const rules = ui.table.charms.map((c) => el(doc, 'li', '', el(doc, 'b', '', c.name), el(doc, 'span', '', c.rule)));
  return el(doc, 'details', 'th-guide rules', el(doc, 'summary', 'obj', 'Rules'), el(doc, 'ul', '', ...rules));
}

function planBox(doc: Document, ui: Ui): HTMLElement {
  const days = subjectLines(ui.table, ui.hand.reading).map((s) =>
    el(doc, 'li', s.fine ? '' : 'wrong', el(doc, 'b', '', s.name), ` · ${s.aim} · ${s.before ? 'freed before' : s.now}`));
  const sleep = el(doc, 'p', 'sleep', 'Sleep ', pips(doc, ui.hand.hours, ui.hand.plan.length, 'pencil'));
  sleep.setAttribute('aria-label', `Pencilled: ${ui.hand.plan.length} of ${ui.hand.hours} hours of sleep`);
  const status = el(doc, 'p', 'th-reading', statusOf(ui.hand.reading));
  status.setAttribute('aria-live', 'polite');
  return el(doc, 'div', 'un-plan', el(doc, 'ul', 'daylist', ...days), sleep, status);
}

function foot(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave): HTMLElement {
  const leaving = !ui.hand.guided && !ui.hand.locked;
  const back = leaving ? el(doc, 'button', 'obj back', 'Back') : inert(doc, 'obj back', 'Back');
  if (leaving) {
    back.type = 'button';
    back.addEventListener('click', () => leave.back());
  }
  back.dataset['key'] = 'back';
  if (walking) return el(doc, 'div', 'th-foot', back);
  const undo = control(doc, ui, { kind: 'undo' }, 'undo', 'again', 'Undo');
  const again = control(doc, ui, { kind: 'clear' }, 'clear', 'again', 'Start again');
  const commit = control(doc, ui, { kind: 'commit' }, 'commit', 'commit', 'Unthread it');
  const price = el(doc, 'span', 'price', el(doc, 'span', '', work.price), ...(work.later === '' ? [] : [el(doc, 'span', 'later', work.later)]));
  return el(doc, 'div', 'th-foot', back, ...(ui.hand.guided ? [] : [undo, again]), price, commit);
}

export function drawSurface(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave): HTMLElement {
  const sub = [work.who, work.due].filter((s) => s !== '').join(' · ');
  const head = el(doc, 'div', 'th-head', el(doc, 'b', 'title', work.title), el(doc, 'span', 'sub', sub));
  const ringSide = el(doc, 'div', 'th-left', el(doc, 'p', 'th-goal', goalOf(ui.table)), drawRing(doc, ui));
  const side = el(doc, 'div', 'th-side', guideBox(doc, ui, walking, () => leave.done()), planBox(doc, ui));
  return el(doc, 'div', 'th un planks', head, el(doc, 'div', 'th-main', ringSide, side), foot(doc, ui, work, walking, leave));
}
