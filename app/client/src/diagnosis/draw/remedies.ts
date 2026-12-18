// The remedies on the shelf, each with the conditions the grimoire lists it for.
import type { CounterView } from '../../api';
import { el } from '../../counter/dom';
import { dayText, shortDayText } from '../../counter/facts';
import { control, type Ui } from './control';

type Way = NonNullable<CounterView['give_way']>;

export const GIVE_WAY_TEACHING = "Either way, what the ring holds back comes back. Giving way costs you nothing: the ring comes undone by itself on the day shown. Releasing it takes a night and the next morning, and must be done by the day shown.";

/** What a remedy costs, from the server's days: "Costs nothing · lapses Mon 16 Mar", "Takes a night and the next morning · by Mon 16 Mar". */
export function wayCostText(cost: Way['costs'][number]): string {
  const day = shortDayText(cost.day);
  return cost.kind === 'lapse' ? `Costs nothing · lapses ${day}` : `Takes a night and the next morning · by ${day}`;
}

/** The grid's foot, before any row is chosen: each ring the choice is about that falls due this week, by its last renewable
 * night ("..., the almswoman's keeping by Thursday 19 March, and the miller's girl's keeping by Thursday 19 March."; the comma
 * before "and" only with three or more). Null for none. */
export function wayRingsText(rings: Way['rings']): string | null {
  const items = rings.map((r) => `${r.subject} by ${dayText(r.by)}`);
  const last = items.pop();
  if (last === undefined) return null;
  const head = items.length === 0 ? '' : `${items.join(', ')}${items.length > 1 ? ',' : ''} and `;
  return `Any ring you don't let go still needs tying again: ${head}${last}.`;
}

export function drawWayRings(doc: Document, visit: CounterView): HTMLElement | null {
  const text = visit.give_way === null || visit.give_way === undefined ? null : wayRingsText(visit.give_way.rings);
  return text === null ? null : el(doc, 'p', 'shop-line dx-way-rings', text);
}

/** The teaching line under the choice, only while the server says it is the first time it is offered. Null otherwise. */
export function drawGiveWayTeaching(doc: Document, visit: CounterView): HTMLElement | null {
  return visit.give_way?.first === true ? el(doc, 'p', 'shop-line dx-teach', GIVE_WAY_TEACHING) : null;
}

export function drawRemedies(doc: Document, ui: Ui, visit: CounterView): HTMLElement {
  const buttons = ui.table.remedies.map((r) => {
    const treats = r.treats.map((id) => ui.table.conditions.find((c) => c.id === id)?.name ?? id).join(' · ');
    const lit = ui.step?.lights.some((p) => p.kind === 'remedy' && p.id === r.id) ?? false;
    const cost = visit.give_way?.costs.find((c) => c.remedy === r.id);
    const b = control(doc, ui, { kind: 'remedy', id: r.id }, `remedy:${r.id}`, `remedy${ui.plan.remedy === r.id ? ' set' : ''}${lit ? ' lit' : ''}`,
      el(doc, 'b', '', r.name), el(doc, 'span', 'treats', treats), ...(cost === undefined ? [] : [el(doc, 'span', 'way-cost', wayCostText(cost))]));
    b.setAttribute('aria-pressed', String(ui.plan.remedy === r.id));
    return b;
  });
  return el(doc, 'div', 'dx-remedies', ...buttons);
}
