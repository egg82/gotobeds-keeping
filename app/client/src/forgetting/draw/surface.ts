// The forgetting surface, drawn whole from the hand: the forgetting's name and the goal, the bundle on the hearth, the
// guide or the rules, the live verdict, and at the foot what lighting costs (the night, and a memory per herb burnt with
// each blank label named) beside the control that does it. The mock-up's "Burning Lettice's bundle".
import { doneBox } from '../../backroom/done';
import type { Leave } from '../../backroom/working';
import { el } from '../../counter/dom';
import { partsEl, priceEl } from '../../counter/figure';
import { commitControl, leaveButton, workingRegion, type Room } from '../../actions/working';
import { decision } from '../../actions/vocabulary';
import type { Job } from '../state';
import { goalOf, priceOf, statusOf } from '../words';
import { drawBundle } from './bundle';
import { control, type Ui } from './control';
import { revealOnOpen } from '../../backroom/rules';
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
  const cuts = ui.table.ties.length > 1 ? [el(doc, 'li', '', el(doc, 'b', '', 'Cuts'), el(doc, 'span', '', 'One cut at a time: cutting a second tie ties the first again.'))] : [];
  return revealOnOpen(traceRules(el(doc, 'details', 'th-guide rules', el(doc, 'summary', 'obj', 'Rules'), el(doc, 'ul', '', ...rules, ...cuts))));
}

function guideBox(doc: Document, ui: Ui, work: Job, walking: boolean, done: () => void, room: Room): HTMLElement {
  if (walking) return doneBox(doc, ui.table.done, done, room);
  const step = ui.hand.step;
  if (!ui.hand.guided || step === null) return rulesBox(doc, ui);
  const steps = ui.table.guide;
  const price = step.act === 'commit' && !ui.table.everyday ? [el(doc, 'p', 'reason price', ...partsEl(doc, priceOf(ui.hand.reading.burnt.length, work.blanks)))] : [];
  const box = el(doc, 'div', 'th-guide', el(doc, 'p', 'now', step.do), el(doc, 'p', 'reason', step.why), ...price,
    pips(doc, steps.length, steps.indexOf(step)));
  box.setAttribute('role', 'status');
  return box;
}

/** The verdict as the fire reads (none for an unguided smoke), then what the asker said to a smoke that missed. */
function verdict(doc: Document, ui: Ui): HTMLElement {
  const now = statusOf(ui.table, ui.hand.reading, ui.hand.guided);
  const status = now === null ? [] : [el(doc, 'p', 'th-reading', now)];
  status.forEach((p) => p.setAttribute('aria-live', 'polite'));
  const miss = ui.hand.miss;
  const said = miss === null ? [] : [el(doc, 'p', 'th-reading th-miss', el(doc, 'b', '', `${miss.speaker.name ?? ''}:`), ` ${miss.spans.map((s) => s.text).join('')}`)];
  said.forEach((p) => p.setAttribute('role', 'status'));
  return el(doc, 'div', 'th-read', ...status, ...said);
}

function foot(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave, room: Room): HTMLElement {
  if (walking) return el(doc, 'div', 'th-foot');
  const leaving = !ui.hand.locked;
  const back = leaveButton(doc, room, leaving ? () => leave.back() : null);
  const again = control(doc, ui, { kind: 'clear' }, 'clear', 'again', 'Start again');
  const light = commitControl(ui.table.everyday ? 'bind_bundle' : 'light_bundle',
    (label) => control(doc, ui, { kind: 'commit' }, 'commit', 'commit', label));
  const price = ui.table.everyday ? priceEl(doc, work.price) : el(doc, 'span', 'price', priceEl(doc, work.price, ''),
    priceEl(doc, priceOf(ui.hand.reading.burnt.length, work.blanks), 'memories'));
  return workingRegion(el(doc, 'div', 'th-foot', back, ...(leave.firstRuns ? [] : [again]), price, light));
}

export function drawSurface(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave, room: Room): HTMLElement {
  const sub = [work.who, work.due].filter((s) => s !== '').join(' · ');
  const head = el(doc, 'div', 'th-head', el(doc, 'b', 'title', work.title), el(doc, 'span', 'sub', sub));
  const goal = goalOf(ui.table);
  const left = el(doc, 'div', 'th-left', ...(goal === null ? [] : [el(doc, 'p', 'th-goal', goal)]), drawBundle(doc, ui));
  const side = el(doc, 'div', 'th-side', guideBox(doc, ui, work, walking, () => leave.done(), room), verdict(doc, ui));
  const ground = ui.table.everyday ? 'counter-day' : 'hearth';
  return decision(el(doc, 'div', `th fg ${ground}`, head, el(doc, 'div', 'th-main', left, side), foot(doc, ui, work, walking, leave, room)));
}
