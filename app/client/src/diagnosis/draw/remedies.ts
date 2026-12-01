// The remedies on the shelf, each with the conditions the grimoire lists it for.
import { el } from '../../counter/dom';
import { control, type Ui } from './control';

export function drawRemedies(doc: Document, ui: Ui): HTMLElement {
  const buttons = ui.table.remedies.map((r) => {
    const treats = r.treats.map((id) => ui.table.conditions.find((c) => c.id === id)?.name ?? id).join(' · ');
    const lit = ui.step?.lights.some((p) => p.kind === 'remedy' && p.id === r.id) ?? false;
    const b = control(doc, ui, { kind: 'remedy', id: r.id }, `remedy:${r.id}`, `remedy${ui.plan.remedy === r.id ? ' set' : ''}${lit ? ' lit' : ''}`,
      el(doc, 'b', '', r.name), el(doc, 'span', 'treats', treats));
    b.setAttribute('aria-pressed', String(ui.plan.remedy === r.id));
    return b;
  });
  return el(doc, 'div', 'dx-remedies', ...buttons);
}
