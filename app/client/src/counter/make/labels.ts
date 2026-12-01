// Ebba's jars: a blank paper label for each memory spent, until the recipe is made again. Nothing is written on them.
import '../book.css';
import { el } from '../dom';

export function blankLabel(doc: Document): HTMLElement {
  const label = el(doc, 'span', 'jar-label ebba blank');
  label.setAttribute('role', 'img');
  label.setAttribute('aria-label', 'A blank label: a memory spent');
  return label;
}

/** The row along the back of the counter, always in view; absent while no memory is spent. */
export function blankRow(doc: Document, spent: number): HTMLElement[] {
  if (spent < 1) return [];
  const row = el(doc, 'div', 'blanks', ...Array.from({ length: spent }, () => blankLabel(doc)));
  row.setAttribute('aria-label', "Ebba's jars");
  return [row];
}
