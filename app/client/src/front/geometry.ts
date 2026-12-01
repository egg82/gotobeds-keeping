// Where the lane's pieces stand, in CSS pixels, for a layer of a given size. Everything is in the art's own 3/4
// projection at one whole-number scale `s`: the causeway keeps parallel edges and its posts stand in straight columns,
// so depth comes from fog and height, never from converging lines.

export interface Lane {
  w: number;
  h: number;
  /** A phone: the plates stack under the house instead of standing under their objects. */
  tall: boolean;
  /** CSS pixels per art pixel for every sprite on the lane. */
  s: number;
  /** CSS pixels per backdrop pixel (the dusk column's sky and fen bands, stretched down only). */
  b: number;
  /** The house's base line, where its wall meets the causeway. */
  base: number;
  /** The horizon, where the backdrop's sky meets the fen. */
  horizon: number;
  /** The backdrop's top edge. */
  top: number;
  cx: number;
}

/** The causeway's half width in art pixels, either side of the door's centre. */
export const CAUSEWAY = 16;
/** The backdrop rows where the dusk column's sky meets its fen (`tools/assets/pixel.py`, a 128 px square). */
const BACKDROP_HORIZON = 61;

export function laneFor(w: number, h: number): Lane {
  const tall = h > w * 1.2;
  const s = Math.max(2, Math.min(5, Math.floor(Math.min(w / 130, h / 185))));
  const b = s + 2;
  const base = Math.round(h * (tall ? 0.56 : 0.64));
  const horizon = base - Math.round((13.75 * s) / b) * b;
  return { w, h, tall, s, b, base, horizon, top: horizon - BACKDROP_HORIZON * b, cx: Math.round(w / 2) };
}

/** The causeway's bands, in the road's colours, starting at backdrop rows 78, 98 and 114 (as the window's road does). */
export function causewayBands(lane: Lane): string {
  const at = (row: number): number => Math.max(0, lane.top + row * lane.b - lane.base);
  return `linear-gradient(#8d9b92 0 ${at(78)}px, #7e8c83 ${at(78)}px ${at(98)}px, #6e7c74 ${at(98)}px ${at(114)}px, #5d6b63 ${at(114)}px)`;
}

/** Positions an element: its top-left at (x, y), sized `w` by `h` art pixels at the lane's scale when given. */
export function place<T extends HTMLElement>(node: T, x: number, y: number, s: number, w?: number, h?: number): T {
  node.style.left = `${Math.round(x)}px`;
  node.style.top = `${Math.round(y)}px`;
  if (w !== undefined && h !== undefined) {
    node.style.width = `${w * s}px`;
    node.style.height = `${h * s}px`;
  }
  return node;
}

/** Centres an element horizontally on `x`, its top at `y`. */
export function centre(node: HTMLElement, x: number, y: number): void {
  node.style.left = `${Math.round(x)}px`;
  node.style.top = `${Math.round(y)}px`;
  node.style.transform = 'translateX(-50%)';
}
