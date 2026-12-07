// The ending's card, once play is over (the API's `end_card`): the ending's name and its line, a plain record in the past
// tense, laid on the room as a sheet. It has no control of its own: every command is refused now, so End is inert and
// the bar's Menu is the way out.
import type { StateView } from '../../api';
import { el } from '../dom';

export function endCardEl(doc: Document, card: NonNullable<StateView['end_card']>): HTMLElement {
  const box = el(doc, 'section', 'sheet end-card', el(doc, 'h2', 'end-title', card.title),
    el(doc, 'p', 'end-line', card.line.spans.map((s) => s.text).join('')));
  box.setAttribute('role', 'status');
  box.dataset['line'] = card.line.id;
  return box;
}
