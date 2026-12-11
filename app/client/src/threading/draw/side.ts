// Beside the ring: the guide's words (or each charm's rule, on demand, once the guide has stepped back), the charms to
// thread, and the goal as the ring reads it now.
import type { Room } from '../../actions/working';
import { doneBox } from '../../backroom/done';
import { sprite } from '../../counter/art';
import { el } from '../../counter/dom';
import { PLACE_LINE, statusOf } from '../words';
import { control, type Ui } from './control';
import { revealOnOpen } from '../../backroom/rules';
import { traceRules } from '../../telemetry';

function pips(doc: Document, total: number, at: number): HTMLElement {
  const row = el(doc, 'span', 'pips');
  row.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < total; i++) row.append(el(doc, 'i', i < at ? 'on' : i === at ? 'now' : ''));
  return row;
}

/** The step the player is on, with how far along the guide it is. */
function stepBox(doc: Document, ui: Ui): HTMLElement {
  const steps = ui.table.guide;
  const step = ui.hand.step;
  const at = step === null ? steps.length : steps.indexOf(step);
  const inHand = step?.act === 'place' && ui.hand.picked === step.charm;
  const box = el(doc, 'div', 'th-guide', el(doc, 'p', 'now', inHand ? PLACE_LINE : step?.do ?? ''), el(doc, 'p', 'reason', step?.why ?? ''), pips(doc, steps.length, at));
  box.setAttribute('role', 'status');
  return box;
}

function rulesBox(doc: Document, ui: Ui): HTMLElement {
  const rules = ui.table.charms.map((c) => el(doc, 'li', '', el(doc, 'b', '', c.name), el(doc, 'span', '', c.rule)));
  return revealOnOpen(traceRules(el(doc, 'details', 'th-guide rules', el(doc, 'summary', 'obj', 'Rules'), el(doc, 'ul', '', ...rules))));
}

export function guideBox(doc: Document, ui: Ui, walking: boolean, back: () => void, room: Room): HTMLElement {
  if (walking) return doneBox(doc, ui.table.done, back, room);
  return ui.hand.guided ? stepBox(doc, ui) : rulesBox(doc, ui);
}

/** Every charm the case offers: tap one, then an empty place. One threaded already sits dimmed; the one in hand is lit. */
export function drawCharms(doc: Document, ui: Ui): HTMLElement {
  const row = el(doc, 'div', 'th-charms');
  row.setAttribute('role', 'group');
  row.setAttribute('aria-label', 'Charms');
  for (const charm of ui.table.charms) {
    const threaded = ui.hand.ring.includes(charm.id);
    const pick = control(doc, ui, { kind: 'pick', charm: charm.id }, `charm-${charm.id}`, 'pick',
      sprite(doc, 'icons', charm.id, 'charm-icon', 'var(--iu)'), el(doc, 'span', '', charm.name));
    if (ui.hand.picked === charm.id) pick.classList.add('set');
    if (threaded) pick.classList.add('threaded');
    pick.setAttribute('aria-pressed', String(ui.hand.picked === charm.id));
    row.append(pick);
  }
  return row;
}

/** The goal as the ring reads it (none for an unguided knot), then what the asker said to a knot that missed. */
export function drawStatus(doc: Document, ui: Ui): HTMLElement {
  const now = statusOf(ui.table, ui.hand.ring, ui.reading, ui.hand.guided);
  const status = now === null ? [] : [el(doc, 'p', 'th-reading', now)];
  status.forEach((p) => p.setAttribute('aria-live', 'polite'));
  const miss = ui.hand.miss;
  const said = miss === null ? [] : [el(doc, 'p', 'th-reading th-miss', el(doc, 'b', '', `${miss.speaker.name ?? ''}:`), ` ${miss.spans.map((s) => s.text).join('')}`)];
  said.forEach((p) => p.setAttribute('role', 'status'));
  return el(doc, 'div', 'th-read', ...status, ...said);
}
