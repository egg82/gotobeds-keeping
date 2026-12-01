// The bottle surface, drawn whole from the hand: the calling's name and the goal, the bottle as pencilled with the items
// beside it, the guide or the rules, the live reading of who would come, and at the foot what sealing costs (the night
// and the years) beside the control that does it. The mock-up's "A layered witch bottle".
import { el, inert } from '../../counter/dom';
import type { Job } from '../state';
import { comesOf, goalOf, statusOf } from '../words';
import { drawBottle, drawTray } from './bottle';
import { control, type Ui } from './control';

export interface Leave {
  /** Leave without sealing (the pencilled bottle is dropped). */
  back(): void;
  /** Back to the room after a calling back walked through. */
  done(): void;
  /** A guided First runs: there is no leaving it half done. */
  firstRuns: boolean;
}

function pips(doc: Document, total: number, on: number): HTMLElement {
  const row = el(doc, 'span', 'pips steps');
  row.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < total; i++) row.append(el(doc, 'i', i < on ? 'on' : ''));
  return row;
}

function rulesBox(doc: Document, ui: Ui): HTMLElement {
  const rules = ui.table.items.map((i) => el(doc, 'li', '', el(doc, 'b', '', i.name), el(doc, 'span', '', i.rule)));
  return el(doc, 'details', 'th-guide rules', el(doc, 'summary', 'obj', 'Rules'), el(doc, 'ul', '', ...rules));
}

function guideBox(doc: Document, ui: Ui, work: Job, walking: boolean, done: () => void): HTMLElement {
  if (walking) {
    const go = el(doc, 'button', 'obj target leave', 'Back to the back room');
    go.type = 'button';
    go.dataset['key'] = 'leave';
    go.addEventListener('click', done);
    return el(doc, 'div', 'th-guide walk', el(doc, 'ul', 'why', ...ui.table.walk.map((w) => el(doc, 'li', '', w))), go);
  }
  const step = ui.hand.step;
  if (!ui.hand.guided || step === null) return rulesBox(doc, ui);
  const steps = ui.table.guide;
  const price = step.act === 'seal' ? [el(doc, 'p', 'reason price', work.years)] : [];
  const box = el(doc, 'div', 'th-guide', el(doc, 'p', 'now', step.do), el(doc, 'p', 'reason', step.why), ...price,
    pips(doc, steps.length, steps.indexOf(step)));
  box.setAttribute('role', 'status');
  return box;
}

function readingBox(doc: Document, ui: Ui): HTMLElement {
  const now = el(doc, 'p', 'th-reading', ui.hand.plan.length === 0 ? 'The bottle is empty.' : `Now: ${comesOf(ui.table, ui.hand.reading)}`);
  now.setAttribute('aria-live', 'polite');
  return el(doc, 'div', 'bt-read', now, el(doc, 'p', 'bt-status', statusOf(ui.hand.reading)));
}

function foot(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave): HTMLElement {
  const leaving = !leave.firstRuns && !ui.hand.locked;
  const back = leaving ? el(doc, 'button', 'obj back', 'Back') : inert(doc, 'obj back', 'Back');
  if (leaving) {
    back.type = 'button';
    back.addEventListener('click', () => leave.back());
  }
  back.dataset['key'] = 'back';
  if (walking) return el(doc, 'div', 'th-foot', back);
  const undo = control(doc, ui, { kind: 'undo' }, 'undo', 'again', 'Take out the top layer');
  const again = control(doc, ui, { kind: 'clear' }, 'clear', 'again', 'Start again');
  const seal = control(doc, ui, { kind: 'seal' }, 'seal', 'commit', 'Seal it');
  return el(doc, 'div', 'th-foot', back, ...(leave.firstRuns ? [] : [undo, again]), el(doc, 'span', 'price', work.price), seal);
}

export function drawSurface(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave): HTMLElement {
  const sub = [work.who, work.due].filter((s) => s !== '').join(' · ');
  const head = el(doc, 'div', 'th-head', el(doc, 'b', 'title', work.title), el(doc, 'span', 'sub', sub));
  const left = el(doc, 'div', 'th-left bt-left', el(doc, 'p', 'th-goal', goalOf(ui.table)), drawBottle(doc, ui), drawTray(doc, ui));
  const side = el(doc, 'div', 'th-side', guideBox(doc, ui, work, walking, () => leave.done()), readingBox(doc, ui));
  return el(doc, 'div', 'th bt planks', head, el(doc, 'div', 'th-main', left, side), foot(doc, ui, work, walking, leave));
}
