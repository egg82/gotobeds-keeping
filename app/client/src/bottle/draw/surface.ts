// The bottle surface, drawn whole from the hand: the calling's name and the goal, the bottle as pencilled with the items
// beside it, the guide or the rules, the live reading of who would come, and at the foot what sealing costs (the night
// and the years, or an everyday bottle's hour) beside the control that does it. The mock-up's "A layered witch bottle".
import { doneBox } from '../../backroom/done';
import type { Leave } from '../../backroom/working';
import { el } from '../../counter/dom';
import { figureEl, priceEl } from '../../counter/figure';
import { commitControl, leaveButton, workingRegion, type Room } from '../../actions/working';
import { decision } from '../../actions/vocabulary';
import type { Job } from '../state';
import { comesOf, goalOf, statusOf } from '../words';
import { drawBottle, drawTray } from './bottle';
import { control, missing, type Ui } from './control';
import { revealOnOpen } from '../../backroom/rules';
import { traceRules } from '../../telemetry';


function pips(doc: Document, total: number, on: number): HTMLElement {
  const row = el(doc, 'span', 'pips steps');
  row.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < total; i++) row.append(el(doc, 'i', i < on ? 'on' : ''));
  return row;
}

function rulesBox(doc: Document, ui: Ui): HTMLElement {
  const rules = ui.table.items.map((i) => el(doc, 'li', '', el(doc, 'b', '', i.name), el(doc, 'span', '', i.rule)));
  return revealOnOpen(traceRules(el(doc, 'details', 'th-guide rules', el(doc, 'summary', 'obj', 'Rules'), el(doc, 'ul', '', ...rules))));
}

function guideBox(doc: Document, ui: Ui, work: Job, walking: boolean, done: () => void, room: Room): HTMLElement {
  if (walking) return doneBox(doc, ui.table.done, done, room);
  const step = ui.hand.step;
  if (!ui.hand.guided || step === null) return rulesBox(doc, ui);
  const steps = ui.table.guide;
  const price = step.act === 'seal' ? [el(doc, 'p', 'reason price', figureEl(doc, work.years))] : [];
  const box = el(doc, 'div', 'th-guide', el(doc, 'p', 'now', step.do), el(doc, 'p', 'reason', step.why), ...price,
    pips(doc, steps.length, steps.indexOf(step)));
  box.setAttribute('role', 'status');
  return box;
}

function readingBox(doc: Document, ui: Ui): HTMLElement {
  const now = el(doc, 'p', 'th-reading', ui.hand.plan.length === 0 ? (ui.table.everyday ? 'The crock is empty.' : 'The bottle is empty.') : `Now: ${comesOf(ui.table, ui.hand.reading)}`);
  now.setAttribute('aria-live', 'polite');
  const status = statusOf(ui.table, ui.hand.reading, ui.hand.guided, missing(ui));
  const miss = ui.hand.miss;
  const said = miss === null ? [] : [el(doc, 'p', 'th-reading bt-miss', el(doc, 'b', '', `${miss.speaker.name ?? ''}:`), ` ${miss.spans.map((s) => s.text).join('')}`)];
  said.forEach((p) => p.setAttribute('role', 'status'));
  return el(doc, 'div', 'bt-read', now, ...(status === null ? [] : [el(doc, 'p', 'bt-status', status)]), ...said);
}

function foot(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave, room: Room): HTMLElement {
  if (walking) return el(doc, 'div', 'th-foot');
  const leaving = !ui.hand.locked;
  const back = leaveButton(doc, room, leaving ? () => leave.back() : null);
  const undo = control(doc, ui, { kind: 'undo' }, 'undo', 'again', 'Take out the top layer');
  const again = control(doc, ui, { kind: 'clear' }, 'clear', 'again', 'Start again');
  const seal = commitControl('seal', (label) => control(doc, ui, { kind: 'seal' }, 'seal', 'commit', label));
  return workingRegion(el(doc, 'div', 'th-foot', back, ...(leave.firstRuns ? [] : [undo, again]), priceEl(doc, work.price), seal));
}

/** The surface over `room`: the back room's planks for a calling back, the front counter by day for an everyday bottle. */
export function drawSurface(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave, room: Room): HTMLElement {
  const sub = [work.who, work.due].filter((s) => s !== '').join(' · ');
  const head = el(doc, 'div', 'th-head', el(doc, 'b', 'title', work.title), el(doc, 'span', 'sub', sub));
  const left = el(doc, 'div', 'th-left bt-left', el(doc, 'p', 'th-goal', goalOf(ui.table)), drawBottle(doc, ui), drawTray(doc, ui));
  const side = el(doc, 'div', 'th-side', guideBox(doc, ui, work, walking, () => leave.done(), room), readingBox(doc, ui));
  const backdrop = ui.table.everyday ? 'counter-day' : 'planks';
  return decision(el(doc, 'div', `th bt ${backdrop}`, head, el(doc, 'div', 'th-main', left, side), foot(doc, ui, work, walking, leave, room)));
}
