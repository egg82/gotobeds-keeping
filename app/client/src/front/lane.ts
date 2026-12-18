// The lane's art, back to front: the dusk sky and fen, the causeway, the far fen, the back fog, the shop, the notice
// board and the lantern post, the causeway's posts, the near reeds and the front fog. Real art only, from the cut set;
// the causeway and the light are drawn in code. All of it is hidden from screen readers.
import { artUrl, sprite, type Kind } from '../counter/art';
import { el } from '../counter/dom';
import { CAUSEWAY, causewayBands, centre, place, type Lane } from './geometry';
import { NAME } from './text';

export interface Look {
  /** A save exists and the shop answered: the window is lit, smoke rises and the board stands by the causeway. */
  lit: boolean;
  /** Loading: the lane in heavy fog. */
  heavyFog: boolean;
  /** 0 shut to 3 open, the door strip's frame. */
  doorFrame: number;
}

export const LANE_SIZE: Record<string, readonly [number, number]> = {
  roof: [108, 78], wall_lit: [106, 32], wall_shut: [106, 32], window_panes: [32, 32], chimney: [14, 11],
  sign_pouch: [16, 16], lantern_post: [14, 24], notice: [32, 20], fen_tree: [14, 27], reeds: [24, 31],
  fen_tuft_a: [9, 14], fen_tuft_b: [16, 16], fen_rock_a: [14, 9], fen_stump_a: [14, 14], post: [4, 12],
};

/** One scenery sprite, its top-left at (x, y), at scale `s`. */
function art(doc: Document, id: string, x: number, y: number, s: number, cls = 'fogged'): HTMLElement {
  const [w, h] = LANE_SIZE[id] ?? [16, 16];
  return place(sprite(doc, 'scenery', id, `lane-art ${cls}`), x, y, s, w, h);
}

/** One scenery sprite standing with its bottom centre at (x, y). */
function stand(doc: Document, id: string, x: number, y: number, s: number, cls = 'fogged'): HTMLElement {
  const [w, h] = LANE_SIZE[id] ?? [16, 16];
  return art(doc, id, x - (w * s) / 2, y - h * s, s, cls);
}

function strip(doc: Document, kind: Kind, id: string, cls: string, frames: number, frame: number, s: number): HTMLElement {
  const node = el(doc, 'span', `lane-strip ${cls}`);
  node.style.backgroundImage = `url(${artUrl(kind, id)})`;
  node.style.backgroundSize = `${16 * frames * s}px ${32 * s}px`;
  node.style.backgroundPosition = `${-16 * s * frame}px 0`;
  node.style.setProperty('--strip', `${-16 * frames * s}px`);
  return node;
}

function glow(doc: Document, x: number, y: number, s: number, size: number): HTMLElement {
  return place(el(doc, 'span', 'lane-glow'), x, y, s, size, size);
}

function fog(doc: Document, lane: Lane, id: 'fog1' | 'fog2', top: number, height: number, drift: number, opacity: number): HTMLElement {
  const { s } = lane;
  const roll = el(doc, 'span', 'lane-fog-roll');
  roll.style.backgroundImage = `url(${artUrl('scenery', id)})`;
  roll.style.backgroundSize = id === 'fog2' ? `${176 * s}px ${(109 * s) / 2}px` : `${176 * s}px ${72 * s}px`;
  const node = el(doc, 'div', `lane-fog ${id}`, roll);
  node.style.top = `${top}px`;
  node.style.height = `${height * s}px`;
  node.style.setProperty('--reach', `${26 * s}px`);
  node.style.setProperty('--drift', `${drift * 26 * s}px`);
  node.style.opacity = String(opacity);
  return node;
}

function ground(doc: Document, lane: Lane): HTMLElement[] {
  const { s, b, top, base, cx, horizon } = lane;
  const backdrop = el(doc, 'div', 'lane-backdrop');
  const edge = Math.max(0, top);
  backdrop.style.background = `url(${artUrl('scenery', 'view_dusk_edge')}) 0 ${top}px / ${b}px ${128 * b}px repeat-x, ` +
    `linear-gradient(#5d6b63 0 ${edge}px, #2c3631 ${edge}px)`;
  const causeway = place(el(doc, 'div', 'lane-causeway'), cx - CAUSEWAY * s, base, s);
  causeway.style.width = `${2 * CAUSEWAY * s}px`;
  causeway.style.height = `${Math.max(0, lane.h - base)}px`;
  causeway.style.background = causewayBands(lane);
  const far = Math.max(1, s - 1);
  const fen = ([['fen_tree', -150], ['fen_stump_a', -112], ['fen_tree', 128], ['reeds', 168], ['fen_tuft_a', -186], ['fen_tuft_b', 96]] as const)
    .map(([id, dx]) => stand(doc, id, cx + dx * far, horizon + 3 * far, far, 'far'));
  return [backdrop, causeway, ...fen];
}

/** The shop. House-local art pixels: the roof at (0, 0), the wall at (1, 78), the door gap centred at x 61. */
function shop(doc: Document, lane: Lane, look: Look): HTMLElement[] {
  const { s, cx, base } = lane;
  const hx = cx - 61 * s, hy = base - 110 * s;
  const x = (ax: number): number => hx + ax * s;
  const y = (ay: number): number => hy + ay * s;
  const parts: HTMLElement[] = [];
  if (look.lit) parts.push(place(strip(doc, 'anim', 'smoke', 'smoke', 4, 0, s), x(76), y(-12), s, 16, 32));
  parts.push(art(doc, 'roof', x(0), y(0), s), art(doc, 'chimney', x(77), y(16), s));
  parts.push(art(doc, look.lit ? 'wall_lit' : 'wall_shut', x(1), y(78), s));
  if (look.lit) parts.push(art(doc, 'window_panes', x(5), y(78), s, 'warm'), glow(doc, x(1), y(72), s, 40));
  parts.push(place(strip(doc, 'anim', 'door_open', 'fogged', 4, look.doorFrame, s), x(53), y(78), s, 16, 32));
  if (look.doorFrame > 0) parts.push(glow(doc, x(45), y(78), s, 32));
  parts.push(art(doc, 'sign_pouch', x(76), y(84), s));
  return parts;
}

/** The shop's name on its board, nailed to the gable: the page's heading, painted over the art. */
export function nameBoard(doc: Document, lane: Lane): HTMLElement {
  const name = el(doc, 'h1', 'lane-name', NAME);
  centre(name, lane.cx - 7 * lane.s, lane.base - 51 * lane.s);
  return name;
}

const loaded = performance.now();

/** The lane's motion plays once per page load and then rests: every lane animation starts at `--since`, so a redraw
 *  part-way through carries each one on from where it was, and a redraw after they have finished draws them at rest. */
export function setSince(root: HTMLElement): void {
  root.style.setProperty('--since', `${Math.round(loaded - performance.now())}ms`);
}

/** Where the notice board and the lantern post stand: the plates for saves and the other device sit under them. */
export function standsFor(lane: Lane): { board: number; post: number } {
  return { board: lane.cx - 100 * lane.s, post: lane.cx + (lane.tall ? 58 : 76) * lane.s };
}

function causeway(doc: Document, lane: Lane, look: Look): HTMLElement[] {
  const { s, base, cx, tall } = lane;
  const { board, post } = standsFor(lane);
  const parts: HTMLElement[] = [];
  if (look.lit && !tall) parts.push(stand(doc, 'notice', board, base + 4 * s, s));
  parts.push(stand(doc, 'lantern_post', post, base + (tall ? 5 : 6) * s, s), glow(doc, post - 18 * s, base - (tall ? 32 : 34) * s, s, 24));
  for (const py of [base + 18 * s, base + 52 * s, base + 100 * s]) {
    if (py > lane.h + 40) continue;
    parts.push(stand(doc, 'post', cx - (CAUSEWAY + 3) * s, py, s), stand(doc, 'post', cx + (CAUSEWAY + 3) * s, py, s));
  }
  parts.push(stand(doc, 'reeds', 14 * s, lane.h + 4 * s, s + 1), stand(doc, 'fen_tuft_a', lane.w - 12 * s, lane.h, s + 1));
  parts.push(stand(doc, 'fen_rock_a', lane.w - 34 * s, lane.h - 6 * s, s));
  return parts;
}

/** Every art layer of the lane, in paint order. */
export function drawLane(doc: Document, lane: Lane, look: Look): HTMLElement[] {
  const { s, horizon, base } = lane;
  const back = fog(doc, lane, 'fog2', horizon - 30 * s, 48, 1, look.heavyFog ? 1 : 0.55);
  const front = fog(doc, lane, 'fog1', base - 14 * s, 36, -1, look.heavyFog ? 0.95 : 0.3);
  const parts = [...ground(doc, lane), back, ...shop(doc, lane, look), ...causeway(doc, lane, look), front];
  for (const p of parts) p.setAttribute('aria-hidden', 'true');
  return parts;
}
