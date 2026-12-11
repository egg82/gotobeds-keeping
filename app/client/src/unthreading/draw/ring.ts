// The keeping on the table as it hangs, every charm at its own place round the cord (the cut set's grey cord, as the
// threading surface lays it: threading/draw/ring.ts), so the ring is the same object on every visit. A charm pencilled
// off keeps its socket, crossed and numbered in the order taken; a charm an earlier releasing took off or freed is an
// empty socket; another visit's charm is drawn dimmed and can't be tapped. An amber stretch runs between every two
// charms acting on each other on the closed-up cord, across the places off between them, so the stretch is where the
// cord would close (the mock-up's pencil arc).
import { artUrl, sprite } from '../../counter/art';
import { el } from '../../counter/dom';
import { captionOf } from '../words';
import { control, type Ui } from './control';

/** Past this many places the captions crowd each other, so the ring is drawn larger and they wrap (unthreading.css). */
const MANY = 7;

/** specs/rings.py's RADIUS over its CORD, as a share of the cord sprite's width. */
const RADIUS_SHARE = 54 / 150;

function art(doc: Document, id: string): HTMLImageElement {
  const img = doc.createElement('img');
  img.className = 'cord-art';
  img.alt = '';
  img.draggable = false;
  img.src = artUrl('rings', id);
  img.addEventListener('error', () => img.remove());
  return img;
}

/** The stretches from place `a` clockwise to place `b` on a cord of `n` places: stretch i runs from place i to i + 1. */
function between(n: number, a: number, b: number): number[] {
  const out: number[] = [];
  for (let i = a; i !== b && out.length < n; i = (i + 1) % n) out.push(i);
  return out;
}

function stretches(doc: Document, ui: Ui): HTMLImageElement[] {
  const n = ui.table.charms.length;
  const { left, acts } = ui.hand.reading;
  const seen = new Set<number>();
  for (const a of acts) {
    const k = left.indexOf(a.by);
    const [from, to] = left[(k + 1) % left.length] === a.on ? [a.by, a.on] : [a.on, a.by];
    for (const i of between(n, from, to)) seen.add(i);
  }
  return [...seen].sort((x, y) => x - y).map((i) => art(doc, `arc${n}_${i}`));
}

function place(doc: Document, ui: Ui, at: number, plain: boolean): HTMLElement {
  const { hand, table } = ui;
  const charm = table.charms[at];
  if (charm === undefined) return el(doc, 'div', 'spot');
  const gone = table.gone.includes(charm.id);
  const other = table.inert.includes(charm.id);
  const off = hand.plan.indexOf(charm.id);
  const socket = gone
    ? el(doc, 'span', 'socket gone', sprite(doc, 'rings', 'socket_empty', 'sk', 'var(--iu)'))
    : el(doc, 'span', `socket${off >= 0 ? ' off' : ''}`, sprite(doc, 'rings', 'socket', 'sk', 'var(--iu)'),
      sprite(doc, 'icons', charm.id, 'charm-icon', 'var(--iu)'));
  if (off >= 0) socket.append(el(doc, 'span', 'cross', '×'), ...(plain ? [] : [el(doc, 'span', 'nth', String(off + 1))]));
  const a = (-90 + (at * 360) / table.charms.length) * (Math.PI / 180);
  const spot = el(doc, 'div', `spot${other ? ' other' : ''}${gone ? ' gone' : ''}`);
  spot.style.left = `${(50 + RADIUS_SHARE * 100 * Math.cos(a)).toFixed(2)}%`;
  spot.style.top = `${(50 + RADIUS_SHARE * 100 * Math.sin(a)).toFixed(2)}%`;
  if (plain) {
    spot.append(socket);
    return spot;
  }
  const button = control(doc, ui, { kind: 'take', charm: charm.id }, `place-${at}`, `place${other ? ' other' : ''}${gone ? ' gone' : ''}`, socket);
  button.setAttribute('aria-label', gone ? `${charm.name}, gone` : other ? `${charm.name}, not tonight`
    : off >= 0 ? `${charm.name}, pencilled off ${off + 1}` : `Pencil off ${charm.name}`);
  const words = captionOf(table, hand.plan, hand.reading, at);
  spot.append(button, el(doc, 'span', 'cap', el(doc, 'b', '', charm.name), off >= 0 && !gone && !other ? el(doc, 'span', 'taken', words) : words));
  return spot;
}

/** `plain`: the ring as a picture, each charm's socket alone, with no frame to tap, no caption and no order badge (a
 * one-way releasing's sheet, where nothing is chosen). */
export function drawRing(doc: Document, ui: Ui, plain = false): HTMLElement {
  const ring = el(doc, 'div', ui.table.charms.length > MANY ? 'th-ring many' : 'th-ring', art(doc, 'cord'), ...stretches(doc, ui));
  for (let at = 0; at < ui.table.charms.length; at++) ring.append(place(doc, ui, at, plain));
  ring.setAttribute('role', 'group');
  ring.setAttribute('aria-label', 'The cord');
  return ring;
}
