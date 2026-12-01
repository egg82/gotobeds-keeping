// The threading surface, drawn whole from the hand: the keeping's name and the goal, the ring, the guide or the rules,
// the charms, the live reading, and at the foot what tying off costs beside the control that does it. The mock-up's
// "Threading Kit's keeping", laid on the brewing table.
import { el, inert } from '../../counter/dom';
import type { Job } from '../state';
import { goalOf } from '../words';
import { control, type Ui } from './control';
import { drawRing } from './ring';
import { drawCharms, drawStatus, guideBox } from './side';

export interface Leave {
  /** Leave without tying off (the ring is dropped). */
  back(): void;
  /** Back to the room after a tied, walked-through ring. */
  done(): void;
}

function head(doc: Document, work: Job): HTMLElement {
  const sub = [work.who, work.due].filter((s) => s !== '').join(' · ');
  return el(doc, 'div', 'th-head', el(doc, 'b', 'title', work.title), el(doc, 'span', 'sub', sub));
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
  const again = control(doc, ui, { kind: 'clear' }, 'clear', 'again', 'Again');
  const tie = control(doc, ui, { kind: 'commit' }, 'commit', 'commit', 'Tie off');
  return el(doc, 'div', 'th-foot', back, ...(ui.hand.guided ? [] : [again]), el(doc, 'span', 'price', work.price), tie);
}

export function drawSurface(doc: Document, ui: Ui, work: Job, walking: boolean, leave: Leave): HTMLElement {
  const ringSide = el(doc, 'div', 'th-left', el(doc, 'p', 'th-goal', goalOf(ui.table)), drawRing(doc, ui));
  const side = el(doc, 'div', 'th-side', guideBox(doc, ui, walking, () => leave.done()), drawCharms(doc, ui), drawStatus(doc, ui));
  return el(doc, 'div', 'th planks', head(doc, work), el(doc, 'div', 'th-main', ringSide, side), foot(doc, ui, work, walking, leave));
}
