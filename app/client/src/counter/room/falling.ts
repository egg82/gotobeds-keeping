// Snow and rain in the window, after ha-habits' weather: snow as three layers of flakes falling at their own pace and
// swaying east, rain as slanting streaks. Positions are a pure function of the look, the view's size in backdrop pixels
// and a tick (milliseconds of page time), so a frame can be redrawn from nothing and nothing in the game follows it.

export interface Look {
  kind: 'snow' | 'rain';
  /** Backdrop pixels of window per flake or streak (more is fewer). */
  cell: number;
  /** Backdrop pixels fallen per millisecond, per layer, nearest last. */
  fall: number[];
  /** A streak's slant and length; a flake is a square. */
  dx: number;
  dy: number;
  alpha: number;
}

const LOOKS: Record<string, Look> = {
  snow: { kind: 'snow', cell: 11, fall: [0.0016, 0.0028, 0.004], dx: 0, dy: 0, alpha: 0.9 },
  rain: { kind: 'rain', cell: 7, fall: [0.03, 0.03, 0.03], dx: 1, dy: 3, alpha: 0.6 },
};

/** The look of the day's weather id; null for fog and any id the page does not know, which the tint and fog carry. */
export function lookOf(weather: string | null): Look | null {
  return LOOKS[weather ?? ''] ?? null;
}

export interface Fleck {
  x: number;
  y: number;
  /** Side of a flake in backdrop pixels (1 or 2); a streak's width is 1. */
  size: number;
}

function hash(i: number, j: number, seed: number): number {
  let h = Math.imul(i + 0x9e3779b1, 0x85ebca6b) ^ Math.imul(j + 0x7f4a7c15, 0xc2b2ae35) ^ Math.imul(seed + 1, 0x27d4eb2f);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
}

const mod = (n: number, m: number): number => ((n % m) + m) % m;

/** Every fleck of one layer at `tick`, inside a view `w` by `h` backdrop pixels, at whole pixels. */
export function layerAt(look: Look, layer: number, w: number, h: number, tick: number): Fleck[] {
  const cell = look.kind === 'snow' ? look.cell + layer * 3 : look.cell;
  const cols = Math.ceil(w / cell) + 1;
  const rows = Math.ceil(h / cell) + 1;
  const span = rows * cell;
  const fall = look.fall[layer] ?? look.fall[0] ?? 0;
  const out: Fleck[] = [];
  const drift = look.kind === 'snow' ? 0.003 : 0;
  for (let i = 0; i < cols; i++) {
    for (let j = 0; j < rows; j++) {
      const seed = layer * 2;
      const sway = look.kind === 'snow' ? Math.sin(tick / 1300 + hash(i, j, seed + 7) * 6.28) * 2 : 0;
      const x = Math.round(mod(i * cell + hash(i, j, seed) * cell + sway + tick * drift, cols * cell));
      const y = Math.round(mod(j * cell + hash(i, j, seed + 1) * cell + tick * fall, span) - cell);
      if (x < 0 || x >= w || y < 0 || y >= h) continue;
      out.push({ x, y, size: look.kind === 'snow' && hash(i, j, seed + 9) < 0.4 ? 2 : 1 });
    }
  }
  return out;
}

/** The look's layers: three for snow, one for rain. */
export function layersOf(look: Look): number {
  return look.kind === 'snow' ? 3 : 1;
}
