// The lane's controls: one plate under each thing on the causeway (the door, the notice board, the lantern post's tag)
// in one nav, and Settings in the corner. On a phone the board and the post don't fit beside the house, so the plates
// stack under it, each with its object as the icon. Plates appear only for what the shop's answer allows.
import { artUrl, type Kind } from '../counter/art';
import { el } from '../counter/dom';
import { centre, type Lane } from './geometry';
import { standsFor } from './lane';
import type { Menu } from './model';
import { slipOf } from './model';
import { NAME, TITLE } from './text';

export type Plate = 'door' | 'saves' | 'device' | 'settings' | 'retry';

export interface PlateHands {
  door(): void;
  saves(): void;
  device(): void;
  settings(): void;
  retry(): void;
}

function plate(doc: Document, key: Plate, cls: string, onTap: () => void, ...children: (Node | string)[]): HTMLButtonElement {
  const b = el(doc, 'button', `obj plate ${cls}`.trim(), ...children);
  b.type = 'button';
  b.dataset['plate'] = key;
  b.addEventListener('click', onTap);
  return b;
}

function label(doc: Document, main: string, sub?: string): HTMLElement {
  const node = el(doc, 'span', 'lbl', main);
  if (sub !== undefined && sub !== '') node.append(el(doc, 'span', 'sub', sub));
  return node;
}

/** A frame of a strip or a whole small sprite as a plate's icon, at a whole-number scale. */
function icon(doc: Document, kind: Kind, id: string, w: number, h: number, sheetW: number, s: number): HTMLElement {
  const node = el(doc, 'span', 'plate-icon');
  node.setAttribute('aria-hidden', 'true');
  node.style.width = `${w * s}px`;
  node.style.height = `${h * s}px`;
  node.style.background = `url(${artUrl(kind, id)}) 0 0 / ${sheetW * s}px ${h * s}px no-repeat`;
  return node;
}

export function settingsPlate(doc: Document, hands: PlateHands): HTMLElement {
  return plate(doc, 'settings', 'corner', () => hands.settings(), label(doc, TITLE.settings));
}

export function retryPlate(doc: Document, lane: Lane, hands: PlateHands): HTMLElement {
  const b = plate(doc, 'retry', 'first', () => hands.retry(), label(doc, TITLE.retry));
  centre(b, lane.cx, lane.base + 12 * lane.s);
  return b;
}

interface Open {
  door: HTMLButtonElement;
  saves: HTMLButtonElement | null;
  device: HTMLButtonElement;
}

function openPlates(doc: Document, menu: Extract<Menu, { kind: 'begin' | 'continue' }>, account: boolean, hands: PlateHands): Open {
  let door: HTMLButtonElement;
  let saves: HTMLButtonElement | null = null;
  if (menu.kind === 'continue') {
    const slip = slipOf(menu.newest);
    const sub = [slip.date ?? slip.number, slip.place].filter((p) => p !== null).join(' · ');
    door = plate(doc, 'door', 'first', () => hands.door(), label(doc, TITLE.continue, sub));
    saves = plate(doc, 'saves', '', () => hands.saves(), label(doc, TITLE.saves), el(doc, 'span', 'count', String(menu.count)));
    saves.setAttribute('aria-label', `${TITLE.saves}, ${menu.count}`);
  } else {
    door = plate(doc, 'door', 'first', () => hands.door(), label(doc, TITLE.begin));
  }
  const device = plate(doc, 'device', '', () => hands.device(), label(doc, account ? TITLE.device : TITLE.code));
  return { door, saves, device };
}

/** The open shop's plates. On a wide lane they stand under their objects; call `space` once they are in the page. */
export function navFor(doc: Document, lane: Lane, menu: Extract<Menu, { kind: 'begin' | 'continue' }>, account: boolean,
  hands: PlateHands): { nav: HTMLElement; space: () => void } {
  const { door, saves, device } = openPlates(doc, menu, account, hands);
  const nav = el(doc, 'nav', lane.tall ? 'plates stack' : 'plates');
  nav.setAttribute('aria-label', NAME);
  if (lane.tall) {
    nav.style.top = `${lane.base + 12 * lane.s}px`;
    door.prepend(icon(doc, 'anim', 'door_open', 16, 32, 64, 2));
    device.prepend(icon(doc, 'props', 'cord_icon', 14, 16, 14, 2));
    const pair = el(doc, 'div', 'pair');
    if (saves !== null) {
      saves.prepend(icon(doc, 'scenery', 'notice', 32, 20, 32, 1));
      pair.append(saves);
    } else {
      pair.classList.add('single');
    }
    pair.append(device);
    nav.append(door, pair);
    return { nav, space: () => liftIntoView(nav, lane) };
  }
  nav.append(door, ...(saves === null ? [] : [saves]), device);
  return { nav, space: () => spaceWide(lane, door, saves, device) };
}

/** A stack the lane's height cannot hold (a long ending's title at the largest text on a narrow phone) rises over the path until its foot is in. */
function liftIntoView(nav: HTMLElement, lane: Lane): void {
  const over = nav.offsetTop + nav.offsetHeight + 8 - lane.h;
  if (over > 0) nav.style.top = `${nav.offsetTop - over}px`;
}

/** Each plate under its object, pushed outward when a narrow lane or a larger text size would make it touch the door's. */
function spaceWide(lane: Lane, door: HTMLElement, saves: HTMLElement | null, device: HTMLElement): void {
  const y = lane.base + 12 * lane.s;
  const gap = 12;
  const half = door.offsetWidth / 2;
  const stands = standsFor(lane);
  centre(door, lane.cx, y);
  if (saves !== null) {
    const w = saves.offsetWidth / 2;
    centre(saves, Math.max(8 + w, Math.min(stands.board, lane.cx - half - gap - w)), y);
  }
  const w = device.offsetWidth / 2;
  centre(device, Math.min(lane.w - 8 - w, Math.max(stands.post, lane.cx + half + gap + w)), y);
}
