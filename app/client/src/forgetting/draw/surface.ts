// The forgetting surface, drawn whole from the hand: the forgetting's name and the goal, the bundle on the hearth, the
// guide or the rules, the live verdict, and at the foot what lighting costs (the night, and a memory per herb burnt with
// each blank label named) beside the control that does it. The mock-up's "Burning Lettice's bundle".
import type { Leave } from '../../backroom/working';
import { el, inert } from '../../counter/dom';
import type { Job } from '../state';
import { goalOf, priceOf, statusOf } from '../words';
import { drawBundle } from './bundle';
import { control, type Ui } from './control';
import { traceRules } from '../../telemetry';

function pips(doc: Document, total: number, on: number): HTMLElement {
  const row = el(doc, 'span', 'pips steps');
  row.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < total; i++) row.append(el(doc, 'i', i < on ? 'on' : ''));
  return row;
}

function rulesBox(doc: Document, ui: Ui): HTMLElement {
  const seen = new Set<string>();
  const rules = ui.table.herbs.filter((h) => !seen.has(h.rule) && seen.add(h.rule))
    .map((h) => el(doc, 'li', '', el(doc, 'b', '', h.short), el(doc, 'span', '', h.rule)));
  return traceRules(el(doc, 'details', 'th-guide rules', el(doc, 'summary', 'obj', 'Rules'), el(doc, 'ul', '', ...rules)));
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
  const price = step.act === 'commit' ? [el(doc, 'p', 'reason price', `${priceOf(ui.hand.reading.burnt.length, work.blanks)}.`)] : [];
  const box = el(doc, 'div', 'th-guide', el(doc, 'p', 'now', step.do), el(doc, 'p', 'reason', step.why), ...price,
    pips(doc, steps.length, steps.indexOf(step)));
  box.setAttribute('role', 'status');
  return box;
}

function verdict(doc: Document, ui: Ui): HTMLElement {
  const line = el(doc, 'p', 'th-reading', statusOf(ui.table, ui.hand.reading));
  line.setAttribute('aria-live', 'polite');
  return line;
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
  const again = control(doc, ui, { kind: 'clear' }, 'clear', 'again', 'Start again');
  const light = control(doc, ui, { kind: 'commit' }, 'commit', 'commit', 'Light the bundle');
  const price = el(doc, 'span', 'price', el(doc, 'span', '', work.price),
    el(doc, 'span', 'memories', priceOf(ui.hand.reading.burnt.length, work.blanks)));
  return el(doc, 'div', 'th-foot', back, ...(leave.firstRuns ? [] : [again]), price, light);
}

export function drawSurface(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave): HTMLElement {
  const sub = [work.who, work.due].filter((s) => s !== '').join(' · ');
  const head = el(doc, 'div', 'th-head', el(doc, 'b', 'title', work.title), el(doc, 'span', 'sub', sub));
  const left = el(doc, 'div', 'th-left', el(doc, 'p', 'th-goal', goalOf(ui.table)), drawBundle(doc, ui));
  const side = el(doc, 'div', 'th-side', guideBox(doc, ui, work, walking, () => leave.done()), verdict(doc, ui));
  return el(doc, 'div', 'th fg hearth', head, el(doc, 'div', 'th-main', left, side), foot(doc, ui, work, walking, leave));
}
