// The loose end the household will light by day: a short black thread end that leaves the herb's tile at the corner
// facing away from the bundle's centre, so it never lands on a thread or a label (a thread runs between herbs, the label
// sits under its tile) and the apex herb's end comes out beside its smoke curl, not on it.
import type { ForgettingView } from '../../api';

const SVG = 'http://www.w3.org/2000/svg';

/**
 * The corner of herb `id`'s tile on the side facing away from the bundle's centre, as `top-right`: a herb dead on the centre
 * line goes right. A herb in the top half hangs its end down from the tile's top corner, so it never rises over the sheet's
 * header; if a thread runs along its row towards that side, or it is in the bottom half, the end hangs from the foot corner.
 */
export function cornerOf(table: ForgettingView, id: string): string {
  const herb = table.herbs.find((h) => h.id === id);
  const right = (herb?.x ?? 50) >= 50;
  const top = (herb?.y ?? 0) < table.height / 2 && !table.ties.some((t) => t.herbs.includes(id) && t.herbs.some((n) => {
    const other = table.herbs.find((h) => h.id === n);
    return other !== undefined && other.id !== id && other.y === herb?.y && other.x > (herb?.x ?? 0) === right;
  }));
  return `${top ? 'top' : 'bottom'}-${right ? 'right' : 'left'}`;
}

/** The end, drawn in code with one slight bend; `data-out` names the corner it leaves from (the stylesheet turns it outward). */
export function looseEnd(doc: Document, table: ForgettingView, id: string): SVGSVGElement {
  const svg = doc.createElementNS(SVG, 'svg');
  svg.setAttribute('class', 'fg-loose');
  svg.setAttribute('data-out', cornerOf(table, id));
  svg.setAttribute('viewBox', '0 0 8 10');
  svg.setAttribute('aria-hidden', 'true');
  const end = doc.createElementNS(SVG, 'path');
  end.setAttribute('d', 'M0.5 0 C3.5 2 1 5.5 3.5 7.5 C4.5 8.3 5 9 5.5 10');
  svg.append(end);
  return svg;
}
