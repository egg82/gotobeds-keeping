// The work surface, drawn whole from the plan: the request, the guide's words (or the rules, on demand), the table with its
// live reading, the remedies, and the two controls that leave it. Nothing else of the shop is on it.
import type { CounterView } from '../../api';
import { el } from '../../counter/dom';
import { commitControl, leaveButton, workingRegion } from '../../actions/working';
import { decision } from '../../actions/vocabulary';
import { takesFigure } from '../../counter/facts';
import { figureEl } from '../../counter/figure';
import type { Script } from '../guide/engine';
import { control, type Ui } from './control';
import { drawDone, drawStep } from './guidebox';
import { drawRemedies } from './remedies';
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

/** The way back and the commit; before an ordinary customer's commit, what serving takes ("Takes 1 h"). */
function foot(doc: Document, ui: Ui, visit: CounterView, walking: boolean, leave: Leave): HTMLElement {
  const commit = commitControl('settle_on_it', (label) => control(doc, ui, { kind: 'commit' }, 'commit', 'commit', label));
  const leaving = !ui.guided && !ui.locked;
  if (walking) return el(doc, 'div', 'dx-foot');
  const back = leaveButton(doc, 'counter', leaving ? () => leave.back() : null);
  const cost = visit.serve_hours > 0 ? [figureEl(doc, takesFigure(visit.serve_hours), 'cost')] : [];
  return workingRegion(el(doc, 'div', 'dx-foot', back, ...cost, commit));
}

export function drawSurface(doc: Document, ui: Ui, visit: CounterView, script: Script | null, walking: boolean, leave: Leave): HTMLElement {
  const box = guideBox(doc, ui, script, walking, leave);
  const main = el(doc, 'div', 'dx-main', drawTable(doc, ui), drawReading(doc, ui), drawRemedies(doc, ui));
  return decision(el(doc, 'div', 'dx', drawRequest(doc, visit, ui.step), ...(box === null ? [] : [box]), main, foot(doc, ui, visit, walking, leave)));
}
