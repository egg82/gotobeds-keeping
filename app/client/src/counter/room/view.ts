// The window's view in layers, back to front, after the mock-up's (and Ostmere's scene manifests): the backdrop (sky bands,
// fen, causeway), then at each of seven depths a fog band, the fen props and a causeway post. Positions are in the
// backdrop's own pixels, measured from its bottom centre, so CSS multiplies them by the view's whole-number scale (--vk)
// and posts stay on the road's edge at any window size.

export interface Depth {
  /** 1 is the post nearest the shop, 7 the one by the horizon. */
  post: number;
  /** Height of the post's foot above the backdrop's bottom edge. */
  bottom: number;
  /** Half the road's width at that height. */
  edge: number;
  /** The post's scale, per unit of --vk; CSS rounds it to a whole number, never under 1. */
  scale: number;
  fog: { bottom: number; height: number; weight: number; seconds: number; layer: 'far' | 'mid' | 'near' };
  props: { id: string; side: -1 | 1; out: number }[];
}

/** The post's scale at each depth, nearest first (the Time Fantasy post is 4 x 12). */
const POST_SCALE = [2.4, 2, 1.7, 1.33, 1, 0.7, 0.6];

/** Fen props from the outdoor tileset, each once, at a post's depth, `out` backdrop pixels beyond the road's edge. */
const PROPS: [string, number, -1 | 1, number][] = [
  ['fen_stump_b', 7, -1, 22], ['fen_tree', 6, 1, 26], ['fen_rock_a', 5, -1, 30], ['fen_tuft_a', 4, 1, 9],
  ['fen_stump_a', 3, 1, 30], ['fen_rock_b', 2, 1, 14], ['fen_tuft_b', 2, -1, 22], ['fen_tuft_a', 1, 1, 44],
];

const LAYERS = ['far', 'mid', 'near'] as const;

/** The seven depths, back to front: the order they are drawn in. */
export function depths(): Depth[] {
  return [7, 6, 5, 4, 3, 2, 1].map((post, n) => {
    const d = (post - 1) / 6;
    const row = 122 - 56 * Math.pow(d, 0.8); // the road's horizon is row 62 of the 128 px backdrop
    const height = 9 + 12 * (1 - d);
    const bottom = 128 - row;
    return {
      post, bottom, edge: 3 + 0.6 * (row - 62), scale: POST_SCALE[post - 1] ?? 1,
      fog: { bottom: bottom - height * 0.1, height, weight: post < 5 ? 0.95 : 0.6, seconds: 34 + post * 9, layer: LAYERS[n % 3] ?? 'far' },
      props: PROPS.filter((p) => p[1] === post).map(([id, , side, out]) => ({ id, side, out })),
    };
  });
}
