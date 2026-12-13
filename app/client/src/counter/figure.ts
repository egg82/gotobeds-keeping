// A quantity, or a change in one, drawn as a figure: a number, an arrow ("0 → 1") or a unit ("2 h", "−3 years"), with at
// most one short naming label. The same figure is said in words for a screen reader, since an arrow or an abbreviation
// does not read aloud as the sentence it stands for. Named states (a trust band, a season) are not figures.
import { el, type Child } from './dom';

export interface Figure {
  /** The one short word that names it ("Stock", "Owed"), or null when its place says what it is. */
  label: string | null;
  /** What is drawn. */
  text: string;
  /** What a screen reader hears: "Stock: 0, then 1". */
  say: string;
}

/** A price or note is drawn as figures among plain phrases: a phrase is its own words, a figure is its text and label. */
export type Part = Figure | string;

export function figure(text: string, say: string, label: string | null = null): Figure {
  return { label, text, say };
}

/** "−3 years", "2 h" and their kin: a count with its unit, `sign` ahead of it when it spends ("−") or gains ("+"). */
export function amount(n: number, unit: string, sign = ''): string {
  return `${sign}${n} ${unit}`;
}

export function plural(n: number, one: string, many = `${one}s`): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** A change in a count: "0 → 1", or the count alone when it does not change. */
export function change(from: number, to: number): string {
  return from === to ? String(from) : `${from} → ${to}`;
}

export function figureEl(doc: Document, f: Figure, className = ''): HTMLElement {
  const node = el(doc, 'span', className === '' ? 'fig' : `fig ${className}`,
    ...(f.label === null ? [] : [el(doc, 'span', 'fig-k', f.label), ' ']), el(doc, 'b', 'fig-v', f.text));
  node.setAttribute('role', 'img');
  node.setAttribute('aria-label', f.say);
  return node;
}

/** A commitment's cost figures ("Takes 2 h", then "1 h left" when the hours refuse it), the second marked short. */
export function costEls(doc: Document, figures: Figure[]): HTMLElement[] {
  return figures.map((f, i) => figureEl(doc, f, i === 0 ? 'cost' : 'cost short'));
}

/** What `partsEl` draws, as plain text: a button that holds them names itself with it, so its name carries what is on it. */
export function partsText(parts: Part[]): string {
  return parts.map((p) => (typeof p === 'string' ? p : `${p.label === null ? '' : `${p.label} `}${p.text}`)).join(' · ');
}

export function partsSay(parts: Part[]): string {
  return parts.map((p) => (typeof p === 'string' ? p : p.say)).join('. ');
}

/** The parts of a price or note, in order, each a figure or its own words, with a dot between. */
export function partsEl(doc: Document, parts: Part[]): Child[] {
  return parts.flatMap((p, i): Child[] => {
    const node = typeof p === 'string' ? p : figureEl(doc, p);
    return i === 0 ? [node] : [' · ', node];
  });
}

/** The span a slip or card keeps its price in. */
export function priceEl(doc: Document, parts: Part[], className = 'price'): HTMLElement {
  return el(doc, 'span', className, ...partsEl(doc, parts));
}
