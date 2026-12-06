// The ring on the brewing table: the cut set's grey cord, an amber stretch over it between every two charms acting on
// each other, and a socket at each place with the charm's icon and what it does now. Places sit on the cord's circle,
// the first at the top and the rest clockwise, as tools/assets/specs/rings.py draws the cord and its stretches.
import type { ThreadingView } from '../../api';
import { artUrl, sprite } from '../../counter/art';
import { el } from '../../counter/dom';
import type { Hand } from '../guide';
import type { Reading } from '../reading';
import { captionOf } from '../words';
import { control, type Ui } from './control';

/** specs/rings.py's RADIUS over its CORD, as a share of the cord sprite's width. */
export const RADIUS_SHARE = 54 / 150;

type CharmView = ThreadingView['charms'][number];

/** How a variant draws the place `at`: its empty mark, or `charm` tied there. */
export type Socket = (doc: Document, ui: Ui, at: number, charm: CharmView | undefined) => HTMLElement;

function art(doc: Document, id: string): HTMLImageElement {
  const img = doc.createElement('img');
  img.className = 'cord-art';
  img.alt = '';
  img.draggable = false;
  img.src = artUrl('rings', id);
  img.addEventListener('error', () => img.remove());
  return img;
}

/** The stretch index for two neighbouring places: stretch i runs from place i to place i + 1. */
function stretchOf(n: number, a: number, b: number): number {
  return (a + 1) % n === b ? a : b;
}

function stretches(doc: Document, n: number, reading: Reading): HTMLImageElement[] {
  const seen = new Set(reading.acts.map((a) => stretchOf(n, a.by, a.on)));
  return [...seen].sort((a, b) => a - b).map((i) => art(doc, `arc${n}_${i}`));
}

function socketArt(hand: Hand, ui: Ui, at: number): string {
  if (hand.ring[at] !== null) return 'socket';
  return ui.target({ kind: 'place', at }) ? 'socket_live' : 'socket_empty';
}

function keepingSocket(doc: Document, ui: Ui, at: number, charm: CharmView | undefined): HTMLElement {
  const socket = el(doc, 'span', 'socket', sprite(doc, 'rings', socketArt(ui.hand, ui, at), 'sk', 'var(--iu)'));
  if (charm !== undefined) socket.append(sprite(doc, 'icons', charm.id, 'charm-icon', 'var(--iu)'));
  return socket;
}

/** Where place `at` of `n` sits in the cord's box, as `left` and `top` shares, and whether its caption goes above it. */
export interface Spot {
  left: string;
  top: string;
  up?: boolean;
  /** The widest the caption may be, as a share of the cord's box, when the variant wraps it. */
  room?: number;
}

/** The keeping's spot: round the cord's circle, the first at the top and the rest clockwise. */
function onCircle(at: number, n: number): Spot {
  const a = (-90 + (at * 360) / n) * (Math.PI / 180);
  return { left: `${(50 + RADIUS_SHARE * 100 * Math.cos(a)).toFixed(2)}%`, top: `${(50 + RADIUS_SHARE * 100 * Math.sin(a)).toFixed(2)}%` };
}

/** A place on the cord: its control round `socket` (the variant's own drawing of the empty place or the charm), its
 * caption, and where it sits (`spotOf`, the circle unless the variant lays its places out otherwise). */
export function place(doc: Document, ui: Ui, at: number, socketOf: Socket = keepingSocket, spotOf: (at: number, n: number) => Spot = onCircle): HTMLElement {
  const { hand, table } = ui;
  const charm = table.charms.find((c) => c.id === hand.ring[at]);
  const socket = socketOf(doc, ui, at, charm);
  const action = charm === undefined ? { kind: 'place' as const, at } : { kind: 'lift' as const, at };
  const label = charm === undefined ? `Place ${at + 1}, empty` : `Place ${at + 1}: ${charm.name}`;
  const button = control(doc, ui, action, `place-${at}`, 'place', socket);
  button.setAttribute('aria-label', label);
  const caption = captionOf(table, hand.ring, ui.reading, at);
  const where = spotOf(at, hand.ring.length);
  const spot = el(doc, 'div', where.up === true ? 'spot up' : 'spot', button);
  if (charm !== undefined) spot.append(el(doc, 'span', 'cap', el(doc, 'b', '', charm.name), caption ?? ''));
  spot.style.left = where.left;
  spot.style.top = where.top;
  if (where.room !== undefined) spot.style.setProperty('--room', String(where.room));
  return spot;
}

export function drawRing(doc: Document, ui: Ui): HTMLElement {
  const n = ui.hand.ring.length;
  const ring = el(doc, 'div', 'th-ring', art(doc, 'cord'), ...stretches(doc, n, ui.reading));
  for (let at = 0; at < n; at++) ring.append(place(doc, ui, at));
  ring.setAttribute('role', 'group');
  ring.setAttribute('aria-label', 'The cord');
  return ring;
}
