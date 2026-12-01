// The shop front every front screen stands in: the counter's wall, edge and planks, with the bookcase, the hearth and
// the window onto the fen as furniture, and a sign with its candle. Real art only; the art is the counter's.
import { sprite, type Kind } from '../counter/art';
import { el } from '../counter/dom';
import { hourOf } from '../counter/room/hour';
import { drawWindow } from '../counter/window';

/** Natural sizes in art pixels of the furniture drawn here (the counter's table has the rest). */
const SIZE: Record<string, readonly [number, number]> = {
  'props/bookcase': [64, 52], 'tiles/hearth': [48, 50], 'props/cord_knots': [14, 24], 'props/book_closed': [9, 12],
  'props/door': [16, 28], 'icons/book': [16, 16], 'icons/note': [16, 16], 'icons/feather': [16, 16],
};

/** A sprite at `scale` whose size this folder knows. */
export function piece(doc: Document, kind: Kind, id: string, scale: string, className = ''): HTMLElement {
  const holder = sprite(doc, kind, id, className, scale);
  const [w, h] = SIZE[`${kind}/${id}`] ?? [16, 16];
  holder.style.width = `calc(${w}px * ${scale})`;
  holder.style.height = `calc(${h}px * ${scale})`;
  return holder;
}

function candle(doc: Document): HTMLElement {
  const flame = el(doc, 'span', 'sprite candle candle_3');
  flame.setAttribute('role', 'img');
  flame.setAttribute('aria-label', 'Candle');
  return el(doc, 'div', 'candle-slot', el(doc, 'span', 'glow'), flame);
}

/** The sign over the door: the page's name on a board, the candle beside it. */
export function sign(doc: Document, name: string, small = false): HTMLElement {
  const title = el(doc, 'h1', `page-name${small ? ' small' : ''}`, name);
  return el(doc, 'div', 'sign-row', el(doc, 'div', 'sign', title), candle(doc));
}

function furniture(doc: Document, full: boolean): HTMLElement[] {
  const win = el(doc, 'div', 'prop win', drawWindow(doc, hourOf({ id: 'night', label: 'Night', closed: false, hoursLeft: 0 })));
  const parts = [
    el(doc, 'div', 'prop case', piece(doc, 'props', 'bookcase', 'var(--u)', 'grade')),
    el(doc, 'div', 'prop hearth', piece(doc, 'tiles', 'hearth', 'var(--u)', 'grade')),
  ];
  return full ? [win, ...parts] : parts;
}

/** `props`: "full" shows the window as well; "slim" leaves it, and on a phone every prop, to the screen's own content. */
export function scene(doc: Document, center: HTMLElement, props: 'full' | 'slim'): HTMLElement {
  const wall = el(doc, 'div', 'front-wall region wall', ...furniture(doc, props === 'full'));
  wall.append(el(doc, 'div', 'front-center', center));
  const room = el(doc, 'div', 'front-scene', wall, el(doc, 'div', 'region front'), el(doc, 'div', 'region planks'));
  room.dataset['props'] = props;
  for (const prop of wall.querySelectorAll('.prop')) prop.setAttribute('aria-hidden', 'true');
  return room;
}
