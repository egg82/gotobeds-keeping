// The work surface, drawn whole from the plan: the request, the guide's words (or the rules, on demand), the table with its
// live reading, the remedies, and the two controls that leave it. Nothing else of the shop is on it. Once a remedy is picked,
// the foot says where it comes from before the commit (the API's `remedy_from`); the remedies themselves stay unmarked.
import type { CounterView } from '../../api';
import { el } from '../../counter/dom';
import { commitControl, leaveButton, workingRegion } from '../../actions/working';
import { decision } from '../../actions/vocabulary';
import { takesFigure } from '../../counter/facts';
import { figureEl } from '../../counter/figure';
import { usesNeedsText } from '../../counter/needs';
import type { Script } from '../guide/engine';
import { complete, type Plan } from '../reading';
import { control, type Ui } from './control';
import { drawDone, drawStep } from './guidebox';
import { drawGiveWayTeaching, drawRemedies, drawWayRings } from './remedies';
import { drawRequest } from './request';
import { drawRules } from './rules';
import { drawReading, drawTable } from './table';

export interface Leave {
  /** Leave without committing (the plan is dropped). */
  back(): void;
  /** Go back to the counter after a committed, walked-through puzzle. */
  done(): void;
}

function guideBox(doc: Document, ui: Ui, script: Script | null, walking: boolean, leave: Leave): HTMLElement | null {
  if (script === null) return drawRules(doc);
  return walking ? drawDone(doc, script, () => leave.done()) : drawStep(doc, script, ui);
}

/** Where the picked remedy comes from, by the API's `remedy_from` for it: "From Ebba's shelf, not your stock" or "Must be made · uses
 * valerian, needs comfrey". Null before a remedy is picked, and for one with neither source. */
export function sourceLine(visit: CounterView, remedy: string | null): string | null {
  const from = visit.remedy_from.find((f) => f.remedy === remedy);
  if (from === undefined) return null;
  if (from.kind === 'story') return null;
  return from.kind === 'shelf' ? "From Ebba's shelf, not your stock" : `Must be made · ${usesNeedsText(from.needs)}`;
}

/** What serving takes: the visit's own hours (an ordinary customer's), else the picked remedy's from `remedy_from` (a story
 * answer that spends the shop's own time). 0 for a free one. */
export function serveHours(visit: CounterView, remedy: string | null): number {
  return visit.serve_hours > 0 ? visit.serve_hours : (visit.remedy_from.find((f) => f.remedy === remedy)?.hours ?? 0);
}

/** The squeeze on the picked remedy, by the API's `squeeze` for it: another open promise waiting on the same input, with
 * too few coming for both ("Wilf is waiting on camphor too, and only one comes before Tuesday 17 March."). Null before a
 * remedy is picked and when there is none. */
export function squeezeLine(visit: CounterView, remedy: string | null): string | null {
  const line = visit.remedy_from.find((f) => f.remedy === remedy)?.squeeze;
  return line === undefined || line === null ? null : line.spans.map((s) => s.text).join('');
}

/** What a greyed "Settle on it" still wants, from which of the two picks is absent: the condition is picked on its column
 * head, the remedy on its card. Null once both are picked, and on a guided puzzle, whose own words say what to do. */
export function missingLine(plan: Plan, guided: boolean): string | null {
  if (guided || complete(plan)) return null;
  if (plan.condition === null) return plan.remedy === null ? 'Choose which it is, and what to give.' : 'Choose which it is.';
  return 'Choose what to give.';
}

/** What the last commit's fizzle says, by the name of the remedy it paired: "Tonic won't help with that." It names no
 * condition and gives no answer. Null with no fizzle. */
export function fizzleLine(ui: Ui): string | null {
  if (ui.fizzled === null) return null;
  const remedy = ui.fizzled;
  const remedyName = ui.table.remedies.find((r) => r.id === remedy)?.name ?? remedy;
  return `${remedyName} won't help with that.`;
}

/** The way back and the commit; before an ordinary customer's commit, what serving takes ("Takes 1 h"), and once a remedy
 * is picked, where it comes from ahead of it, with any squeeze on it, and why a commit fizzled, under the controls. */
function foot(doc: Document, ui: Ui, visit: CounterView, walking: boolean, leave: Leave): HTMLElement {
  const commit = commitControl('settle_on_it', (label) => control(doc, ui, { kind: 'commit' }, 'commit', 'commit', label));
  const leaving = !ui.guided && !ui.locked;
  if (walking) return el(doc, 'div', 'dx-foot');
  const back = leaveButton(doc, 'counter', leaving ? () => leave.back() : null);
  const hours = serveHours(visit, ui.plan.remedy);
  const cost = hours > 0 ? [figureEl(doc, takesFigure(hours), 'cost')] : [];
  const source = sourceLine(visit, ui.plan.remedy);
  const where = source === null ? [] : [el(doc, 'span', 'source', source), ...(cost.length > 0 ? [' · '] : [])];
  const middle = where.length + cost.length === 0 ? [] : [el(doc, 'span', 'dx-cost', ...where, ...cost)];
  const missing = missingLine(ui.plan, ui.guided);
  const squeeze = squeezeLine(visit, ui.plan.remedy);
  const fizzle = fizzleLine(ui);
  const why = [...(squeeze === null ? [] : [el(doc, 'p', 'shop-line squeeze', squeeze)]), ...(missing === null ? [] : [el(doc, 'p', 'shop-line missing', missing)]),
    ...(fizzle === null ? [] : [el(doc, 'p', 'shop-line fizzled', fizzle)])];
  why.forEach((p) => p.setAttribute('role', 'status'));
  return workingRegion(el(doc, 'div', 'dx-foot', back, ...middle, commit, ...why));
}

export function drawSurface(doc: Document, ui: Ui, visit: CounterView, script: Script | null, walking: boolean, leave: Leave): HTMLElement {
  const box = guideBox(doc, ui, script, walking, leave);
  const under = [drawWayRings(doc, visit), drawGiveWayTeaching(doc, visit)].filter((e) => e !== null);
  const main = el(doc, 'div', 'dx-main', drawTable(doc, ui), drawReading(doc, ui), drawRemedies(doc, ui, visit), ...under);
  return decision(el(doc, 'div', 'dx', drawRequest(doc, visit, ui.step), ...(box === null ? [] : [box]), main, foot(doc, ui, visit, walking, leave)));
}
