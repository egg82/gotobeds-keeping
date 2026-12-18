// The "Lapses" list the end sheet and a wait's preview share: each lapse's line, with the server's words under it.
import { el } from '../dom';
import type { Lapse } from './letgo';

export function lapseList(doc: Document, lapses: Lapse[]): HTMLElement {
  const box = el(doc, 'div', 'wait-list', el(doc, 'b', 'k', 'Lapses'));
  box.append(el(doc, 'ul', 'let-go', ...lapses.map((lapse) => el(doc, 'li', '', lapse.line,
    ...(lapse.under === null ? [] : [el(doc, 'span', lapse.ring === true ? 'lapse-under lapse-ring' : 'lapse-under', lapse.under)])))));
  return box;
}
