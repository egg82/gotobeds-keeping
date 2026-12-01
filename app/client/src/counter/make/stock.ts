// What the shop holds, on the counter top beside the mortar: each thing's icon where it has one, its name and the count
// the API gives. Nothing is grouped, guessed or left out.
import type { StockView } from '../../api';
import { sprite } from '../art';
import { el } from '../dom';
import { heldOf } from './rows';

export function drawStock(doc: Document, stock: StockView[]): HTMLElement {
  const rows = stock.map(heldOf).map((held) => {
    const icon = held.icon === null ? el(doc, 'span', 'no-icon') : sprite(doc, 'icons', held.icon, 'icon grade', 'var(--su)');
    const li = el(doc, 'li', 'held', icon, el(doc, 'span', 'name', held.name), el(doc, 'span', 'count', held.count));
    li.dataset['id'] = held.id;
    return li;
  });
  const list = el(doc, 'ul', 'held-list', ...(rows.length > 0 ? rows : [el(doc, 'li', 'held none', 'Empty')]));
  const box = el(doc, 'section', 'stock', el(doc, 'b', 'k', 'Stock'), list);
  box.setAttribute('aria-label', 'Stock');
  return box;
}
