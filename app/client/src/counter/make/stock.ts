// What the shop holds, on the counter top as the mock-up's trays: one tray per kind of thing, each thing its icon where it
// has one, its name and the count the API gives. Nothing is left out or guessed; a thing with no icon shows none.
import type { StockView } from '../../api';
import { sprite } from '../art';
import { el } from '../dom';
import { ebbaNoteText, NO_MORE_TEXT } from '../talk/holdings';
import { traysOf, type Held } from './rows';

function tile(doc: Document, held: Held): HTMLElement {
  const li = el(doc, 'li', 'held');
  if (held.icon !== null) li.append(sprite(doc, 'icons', held.icon, 'icon grade', 'var(--iu)'));
  li.append(el(doc, 'span', 'name', held.name), el(doc, 'span', 'count', held.count));
  if (held.noMore) {
    li.append(el(doc, 'span', 'no-more', NO_MORE_TEXT), ...held.ebbaNotes.map((n) => el(doc, 'span', 'no-more', ebbaNoteText(n))));
    if (held.ebbaNotes.length > 0) li.classList.add('noted');
  }
  li.dataset['id'] = held.id;
  return li;
}

export function drawStock(doc: Document, stock: StockView[]): HTMLElement {
  const box = el(doc, 'section', 'stock trays');
  box.setAttribute('aria-label', 'Stock');
  const trays = traysOf(stock);
  if (trays.length === 0) box.append(el(doc, 'div', 'tray', el(doc, 'b', 'tray-h', 'Stock'), el(doc, 'span', 'held-none', 'Empty')));
  for (const tray of trays) {
    const group = el(doc, 'div', 'tray', el(doc, 'b', 'tray-h', tray.label), el(doc, 'ul', 'held-list', ...tray.held.map((h) => tile(doc, h))));
    group.setAttribute('role', 'group');
    group.setAttribute('aria-label', tray.label);
    group.style.setProperty('--n', String(tray.held.length));
    box.append(group);
  }
  return box;
}
