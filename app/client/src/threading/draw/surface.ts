// The threading surface, drawn whole from the hand: the keeping's name and the goal, the ring, the guide or the rules,
// the charms, the live reading, and at the foot what tying off costs beside the control that does it. The mock-up's
// "Threading Kit's keeping", laid on the brewing table.
import type { Leave } from '../../backroom/working';
import { el } from '../../counter/dom';
import { priceEl, type Part } from '../../counter/figure';
import { commitControl, leaveButton, workingRegion, type Room } from '../../actions/working';
import { decision } from '../../actions/vocabulary';
import type { Job } from '../state';
import { withSide } from '../reading';
import { goalOf, missLine, subjectName } from '../words';
import { control, type Ui } from './control';
import { drawKnot } from './knot';
import { drawRing } from './ring';
import { drawCharms, drawStatus, guideBox } from './side';

function head(doc: Document, work: Job): HTMLElement {
  const sub = [work.who, work.due].filter((s) => s !== '').join(' · ');
  return el(doc, 'div', 'th-head', el(doc, 'b', 'title', work.title), el(doc, 'span', 'sub', sub));
}

/** The price beside the tie-off: the side price while the ring as threaded holds the side subject, else the clean one. */
function priceOf(ui: Ui, work: Job): Part[] {
  const side = ui.table.side;
  return side !== null && work.sidePrice !== null && withSide(ui.table, ui.reading) ? work.sidePrice(subjectName(ui.table, side)) : work.price;
}

function foot(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave, room: Room): HTMLElement {
  if (walking) return el(doc, 'div', 'th-foot');
  const leaving = !ui.hand.locked;
  const back = leaveButton(doc, room, leaving ? () => leave.back() : null);
  const again = control(doc, ui, { kind: 'clear' }, 'clear', 'again', 'Again');
  const tie = commitControl('tie_off', (label) => control(doc, ui, { kind: 'commit' }, 'commit', 'commit', label));
  const miss = missLine(ui.table, ui.hand.ring, ui.reading, ui.hand.guided);
  const why = miss === null ? [] : [el(doc, 'p', 'shop-line missing', miss)];
  why.forEach((p) => p.setAttribute('role', 'status'));
  return workingRegion(el(doc, 'div', 'th-foot', back, ...(ui.hand.guided ? [] : [again]), priceEl(doc, priceOf(ui, work)), tie, ...why));
}

/** The surface over `room`: the back room's planks for a keeping, the front counter by day for a knot. */
export function drawSurface(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave, room: Room): HTMLElement {
  const ringSide = el(doc, 'div', 'th-left', el(doc, 'p', 'th-goal', goalOf(ui.table)), ui.table.everyday ? drawKnot(doc, ui) : drawRing(doc, ui));
  const side = el(doc, 'div', 'th-side', guideBox(doc, ui, walking, () => leave.done(), room), drawCharms(doc, ui), drawStatus(doc, ui));
  const backdrop = ui.table.everyday ? 'counter-day' : 'planks';
  return decision(el(doc, 'div', `th ${backdrop}`, head(doc, work), el(doc, 'div', 'th-main', ringSide, side), foot(doc, ui, work, walking, leave, room)));
}
