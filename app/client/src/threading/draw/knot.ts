// A daylight knot's cord, drawn in code as the counter variant's own look: a thin, slack thread in the asker's colour
// through the places, and a tied knot with the charm hanging from it at each place, not the keeping's white circle,
// round sockets and amber stretches. The thread is open, as the rules read it (`Case.open`): it does not come back
// round, and an end hangs loose past the first place and past the last, with a gap between them. The places sit where
// the keeping's do (`place`), so the rules stay positional.
import { sprite } from '../../counter/art';
import { el } from '../../counter/dom';
import { place, RADIUS_SHARE } from './ring';
import type { Ui } from './control';

const SVG = 'http://www.w3.org/2000/svg';
/** The cord's box in art pixels, as `.th-ring` is 150 wide. */
const BOX = 150;
const MID = BOX / 2;
const RADIUS = BOX * RADIUS_SHARE;

function at(i: number, n: number): [number, number] {
  const a = (-90 + (i * 360) / n) * (Math.PI / 180);
  return [MID + RADIUS * Math.cos(a), MID + RADIUS * Math.sin(a)];
}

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

/** How far past the first and the last place a loose end hangs, in places: well short of half, so the two ends do not meet. */
const END = 0.34;

/** The thread through the `n` places of case `id`, with a loose end at each side: it lies on the counter seen from
 * above, so each stretch bows a little outward, away from the ring's middle, by an amount fixed per case and stretch
 * (a share of its length, varied so no two are quite alike), and the whole reads as one slack thread, not a loop. */
export function threadPath(n: number, id: string): string {
  const points = [at(-END, n), ...Array.from({ length: n }, (_, i) => at(i, n)), at(n - 1 + END, n)];
  const [first = [MID, MID]] = points;
  let d = `M${first[0].toFixed(1)} ${first[1].toFixed(1)}`;
  points.slice(0, -1).forEach(([x, y], i) => {
    const [nx, ny] = points[i + 1] ?? first;
    const [dx, dy] = [nx - x, ny - y];
    const len = Math.hypot(dx, dy) || 1;
    const [mx, my] = [(x + nx) / 2, (y + ny) / 2];
    const out = (mx - MID) * -dy + (my - MID) * dx >= 0 ? 1 : -1;  // the chord's normal that points away from the middle
    const sag = len * (0.12 + 0.12 * jitter(id, i)) * out;
    d += ` Q${(mx - (dy / len) * sag).toFixed(1)} ${(my + (dx / len) * sag).toFixed(1)} ${nx.toFixed(1)} ${ny.toFixed(1)}`;
  });
  return d;
}

function cord(doc: Document, n: number, id: string): SVGElement {
  const svg = svgEl(doc, 'svg', { class: 'knot-cord', viewBox: `0 0 ${BOX} ${BOX}`, 'aria-hidden': 'true' });
  svg.append(svgEl(doc, 'path', { class: 'thread', d: threadPath(n, id) }));
  return svg;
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
  const knot = el(doc, 'div', 'th-ring th-knot');
  if (ui.table.thread != null) knot.style.setProperty('--thread', ui.table.thread);
  knot.append(cord(doc, n, ui.table.id));
  for (let i = 0; i < n; i++) knot.append(place(doc, ui, i, socket));
  knot.setAttribute('role', 'group');
  knot.setAttribute('aria-label', 'The thread');
  return knot;
}
