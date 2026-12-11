// A daylight knot's cord, drawn in code as the counter variant's own look: one slack thread in the asker's colour
// hanging across the surface, a tied knot with the charm hanging from it at each place, spaced along it in order, the
// first place near its left end and the last near its right, and a loose end trailing down past each end place. Not the
// keeping's circle, white cord, round sockets or amber stretches. The thread is open, as the rules read it
// (`Case.open`): it does not come back round, and nothing here lays places out on a circle (`place`'s own spot, the
// keeping's, is replaced by `spotOf`).
import { sprite } from '../../counter/art';
import { el } from '../../counter/dom';
import { place, type Spot } from './ring';
import type { Ui } from './control';

const SVG = 'http://www.w3.org/2000/svg';
/** The thread's box in art pixels; `.th-knot` keeps this shape at any width. */
export const WIDTH = 300;
export const HEIGHT = 170;
/** The line's height, and the margin the end places keep from each side so a caption can stand beside them. */
const LINE = 90;
const MARGIN = 54;
/** How far the loose ends run on past the end places, sideways and down. */
const TRAIL = [28, 40] as const;

function svgEl(doc: Document, tag: string, attrs: Record<string, string>): SVGElement {
  const node = doc.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

/** A small number in [0, 1) fixed by `id` and `i`, the same on every draw (FNV-1a over the text). */
function jitter(id: string, i: number): number {
  let h = 2166136261;
  for (const c of `${id}:${i}`) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return ((h >>> 0) % 1000) / 1000;
}

/** The point of place `i` of `n` on the thread of case `id`: evenly spaced left to right, each a little off the line by an
 * amount fixed per case and place, so the thread reads as slack and not ruled. */
export function pointOf(i: number, n: number, id: string): [number, number] {
  return [MARGIN + ((WIDTH - 2 * MARGIN) * i) / (n - 1), LINE + (jitter(id, i) - 0.5) * 4];
}

/** The thread through the `n` places of case `id`, with a loose end trailing down past each end place: each stretch
 * between places hangs below its chord, by a share of its length fixed per case and stretch (varied so no two are quite
 * alike), and the places sit only a little off the line, so the thread reads as sagging between its knots. */
export function threadPath(n: number, id: string): string {
  const spots = Array.from({ length: n }, (_, i) => pointOf(i, n, id));
  const first = spots[0] ?? [MARGIN, LINE];
  const last = spots[n - 1] ?? first;
  const points: [number, number][] = [[first[0] - TRAIL[0], first[1] + TRAIL[1]], ...spots, [last[0] + TRAIL[0], last[1] + TRAIL[1]]];
  const [start = first] = points;
  let d = `M${start[0].toFixed(1)} ${start[1].toFixed(1)}`;
  points.slice(0, -1).forEach(([x, y], i) => {
    const [nx, ny] = points[i + 1] ?? start;
    const len = Math.hypot(nx - x, ny - y);
    const sag = len * (0.15 + 0.08 * jitter(id, n + i));
    d += ` Q${((x + nx) / 2).toFixed(1)} ${((y + ny) / 2 + sag).toFixed(1)} ${nx.toFixed(1)} ${ny.toFixed(1)}`;
  });
  return d;
}

function cord(doc: Document, n: number, id: string): SVGElement {
  const svg = svgEl(doc, 'svg', { class: 'knot-cord', viewBox: `0 0 ${WIDTH} ${HEIGHT}`, 'aria-hidden': 'true' });
  const d = threadPath(n, id);
  svg.append(svgEl(doc, 'path', { class: 'thread-lit', d }), svgEl(doc, 'path', { class: 'thread', d }));
  return svg;
}

/** Whether place `at` of `n` has its caption above the thread: the two end places do, since the loose ends trail down
 * past them, and the places between alternate from the first one down, so a caption has the room of two places' spacing
 * (one, for the pair of neighbours on the same side when `n` is even). */
export function captionUp(at: number, n: number): boolean {
  return at === 0 || at === n - 1 || at % 2 === 0;
}

/** Where place `at` of `n` sits: on the thread, its caption on its side wrapped to the room it has: up to the nearest
 * caption on the same side, and no wider than twice the room beside it to the edge of the box. */
function spotOf(id: string): (at: number, n: number) => Spot {
  return (at, n) => {
    const [x, y] = pointOf(at, n, id);
    const near = Array.from({ length: n }, (_, j) => j).filter((j) => j !== at && captionUp(j, n) === captionUp(at, n))
      .map((j) => Math.abs(pointOf(j, n, id)[0] - x));
    const room = Math.min(Math.min(...near, WIDTH) - 4, 2 * Math.min(x, WIDTH - x) - 4);
    return { left: `${((x / WIDTH) * 100).toFixed(2)}%`, top: `${((y / HEIGHT) * 100).toFixed(2)}%`, up: captionUp(at, n),
      room: Number(((room / WIDTH) * 100).toFixed(2)) };
  };
}

/** An overhand knot, two small loops round a turn, at the place's point; the thread's own colour, nothing amber. */
function tied(doc: Document): SVGElement {
  const svg = svgEl(doc, 'svg', { class: 'knot-tie', viewBox: '0 0 22 30', 'aria-hidden': 'true' });
  svg.append(
    svgEl(doc, 'ellipse', { class: 'loop', cx: '6.8', cy: '10', rx: '5.4', ry: '3.2', transform: 'rotate(-32 6.8 10)' }),
    svgEl(doc, 'ellipse', { class: 'loop', cx: '15.2', cy: '10', rx: '5.4', ry: '3.2', transform: 'rotate(32 15.2 10)' }),
    svgEl(doc, 'circle', { class: 'turn', cx: '11', cy: '10', r: '2.6' }));
  return svg;
}

/** An empty place is a bare loop in the thread; a place with a charm is a knot with the charm's icon hanging from it. */
function socket(doc: Document, _ui: Ui, _at: number, charm: { id: string } | undefined): HTMLElement {
  if (charm !== undefined) return el(doc, 'span', 'socket knot-held', tied(doc), sprite(doc, 'icons', charm.id, 'charm-icon', 'var(--iu)'));
  const gap = svgEl(doc, 'svg', { class: 'knot-tie', viewBox: '0 0 22 22', 'aria-hidden': 'true' });
  gap.append(svgEl(doc, 'circle', { class: 'gap', cx: '11', cy: '11', r: '4' }));
  return el(doc, 'span', 'socket knot-bare', gap);
}

export function drawKnot(doc: Document, ui: Ui): HTMLElement {
  const n = ui.hand.ring.length;
  const knot = el(doc, 'div', 'th-knot');
  if (ui.table.thread != null) knot.style.setProperty('--thread', ui.table.thread);
  knot.append(cord(doc, n, ui.table.id));
  for (let i = 0; i < n; i++) knot.append(place(doc, ui, i, socket, spotOf(ui.table.id)));
  knot.setAttribute('role', 'group');
  knot.setAttribute('aria-label', 'The thread');
  return knot;
}
