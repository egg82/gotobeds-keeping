// The ledger on the wall: each open commission pinned as a note with the villager and the day it is servable through.
// A date, never a countdown.
import type { LedgerView } from '../../api';
import { el } from '../dom';
import { dayText } from '../facts';

export function drawLedger(doc: Document, entries: LedgerView[]): HTMLElement {
  const wall = el(doc, 'ul', 'ledger');
  wall.setAttribute('aria-label', 'Commissions');
  for (const entry of entries) {
    const note = el(doc, 'li', 'note', el(doc, 'b', 'who', entry.villager.name), el(doc, 'span', 'due', `By ${dayText(entry.due)}`));
    note.dataset['visit'] = entry.visit;
    wall.append(note);
  }
  return wall;
}
