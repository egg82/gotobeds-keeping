// Ebba's jars: a jar with a blank paper label for each memory spent, until the recipe is made again. Nothing is written on them.
// Beside them, the label the shopkeeper kept back once an ending's scene keeps one: blank, or in their own hand.
import type { KeptLabelView } from '../../api';
import { sprite } from '../art';
import '../book.css';
import { el } from '../dom';

export function blankLabel(doc: Document): HTMLElement {
  const label = el(doc, 'span', 'jar-label ebba blank');
  label.setAttribute('role', 'img');
  label.setAttribute('aria-label', 'A blank label: a memory spent');
  return label;
}

const jarFace = (doc: Document) => [sprite(doc, 'icons', 'jar_wide_blue', 'icon grade', 'var(--iu)'), el(doc, 'span', 'jar-label ebba blank')];

/** A jar on the counter: the jar's glass with a blank paper label on its face, said as `say`. */
function jarSaying(doc: Document, say: string): HTMLElement {
  const jar = el(doc, 'span', 'ebba-jar', ...jarFace(doc));
  jar.setAttribute('role', 'img');
  jar.setAttribute('aria-label', say);
  return jar;
}

/** One of Ebba's jars: a memory spent. A tap says what the jar's label holds, as the room's line (`said`), when the shop
 * has one. */
export function blankJar(doc: Document, said: (() => void) | null = null): HTMLElement {
  if (said === null) return jarSaying(doc, 'A blank label: a memory spent');
  const jar = el(doc, 'button', 'ebba-jar', ...jarFace(doc));
  jar.type = 'button';
  jar.setAttribute('aria-label', 'A blank label: a memory spent');
  jar.addEventListener('click', said);
  return jar;
}

/** The label kept back: in the shopkeeper's upright hand with the name on it, or one they can't place. */
export function keptLabel(doc: Document, kept: KeptLabelView): HTMLElement {
  if (kept.name !== null) return el(doc, 'span', 'jar-label kept', kept.name);
  return jarSaying(doc, "A label you can't place");
}

export interface Blanks {
  /** Memories spent: a blank label each. */
  spent: number;
  kept: KeptLabelView | null;
  /** The shopkeeper has forgotten Ebba, so the row no longer names the jars as hers. */
  forgotEbba: boolean;
  /** What a tap on a blank jar says (the API's `blank_line`); null while the shop has none. */
  line: string | null;
}

/** The row along the back of the counter, always in view; absent while no memory is spent and no label is kept. */
export function blankRow(doc: Document, b: Blanks, say: (line: string) => void): HTMLElement[] {
  if (b.spent < 1 && b.kept === null) return [];
  const kept = b.kept === null ? [] : [keptLabel(doc, b.kept)];
  const jars = el(doc, 'div', 'jars', ...Array.from({ length: b.spent }, () => blankJar(doc, b.line === null ? null : () => say(b.line ?? ''))));
  jars.style.setProperty('--n', String(b.spent));
  jars.style.setProperty('--pairs', String(Math.ceil(b.spent / 2)));
  jars.classList.toggle('tiered', b.spent > 1);
  const row = el(doc, 'div', 'blanks', ...(b.spent > 0 ? [jars] : []), ...kept);
  row.setAttribute('aria-label', b.forgotEbba ? 'The jars' : "Ebba's jars");
  return [row];
}
