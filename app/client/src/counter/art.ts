// The bought art is served by the web pods from the assets volume at /assets/<kind>/<id>.png and never bundled
// (docs/engineering/shipping.md, "Assets"). Without the volume every request is a 404: a sprite then becomes an empty
// box of its own size, so the room keeps its shape and shows no broken-image icons.
import { el } from './dom';
import { ROOM_SIZE } from './room/sizes';

export type Kind = 'anim' | 'faces' | 'frames' | 'icons' | 'paper' | 'props' | 'rings' | 'room' | 'scenery' | 'tiles';

export function artUrl(kind: Kind, id: string): string {
  return `/assets/${kind}/${id}.png`;
}

/** Natural size in art pixels of every cut file `sprite` draws, read off the cut set's files (trimmed to their opaque box, so
 * the cutting specs cannot give them); the icons are all 16 x 16, the fallback. test/counter/art/sprite-sizes.test.ts holds the list whole. */
export const SIZE: Record<string, readonly [number, number]> = {
  'faces/bryony': [46, 48], 'faces/coldhythe': [48, 48], 'faces/kit': [48, 48], 'faces/lettice': [43, 48],
  'faces/nan': [48, 48], 'faces/josiah': [45, 48], 'faces/wilf': [48, 48], 'faces/abner': [48, 48], 'faces/agnes': [48, 48],
  'faces/amos': [48, 48], 'faces/cobb': [42, 48], 'faces/hob': [48, 48], 'faces/ivy': [48, 48], 'faces/tom': [48, 48],
  'faces/wat': [48, 48], 'rings/tight': [56, 72], 'rings/slack': [56, 72], 'rings/disc': [24, 24], 'rings/socket': [22, 22],
  'rings/socket_empty': [22, 22], 'rings/socket_live': [22, 22], 'props/door': [16, 28], 'props/crock': [14, 21], 'props/cord_icon': [14, 16], 'props/cord_knots': [14, 24], 'props/window_frame': [14, 14],
  'scenery/post': [4, 12], 'scenery/figure': [17, 30], 'scenery/crowd0_up': [17, 30], 'scenery/crowd0_left': [15, 30],
  'scenery/crowd1_up': [17, 29], 'scenery/crowd1_left': [15, 28], 'scenery/crowd2_up': [17, 30], 'scenery/crowd2_left': [15, 30],
  'scenery/crowd3_up': [17, 28], 'scenery/crowd3_left': [15, 28], 'scenery/crowd4_up': [17, 29], 'scenery/crowd4_left': [15, 29], 'scenery/reeds': [24, 31], 'scenery/fen_tuft_a': [9, 14],
  'scenery/fen_tuft_b': [16, 16], 'scenery/fen_tree': [14, 27], 'scenery/fen_stump_a': [14, 14],
  'scenery/fen_stump_b': [16, 13], 'scenery/fen_rock_a': [14, 9], 'scenery/fen_rock_b': [9, 7],
  'scenery/fen_tree_winter': [26, 29], 'scenery/fen_tuft_a_winter': [9, 12], 'scenery/fen_tuft_b_winter': [13, 14],
  'scenery/fen_tuft_a_green': [8, 7], 'scenery/fen_tuft_b_green': [12, 11],
  'scenery/fen_tuft_a_harvest': [9, 14], 'scenery/fen_tuft_b_harvest': [15, 14], 'scenery/fen_tree_green': [14, 27],
  'scenery/fen_tree_harvest': [14, 27], 'scenery/sill_thaw': [9, 8],
  'scenery/sill_green': [12, 10], 'scenery/sill_harvest': [11, 10],
  ...Object.fromEntries(['winter', 'green', 'harvest'].flatMap((s) => [
    [`scenery/fen_stump_a_${s}`, [14, 14]], [`scenery/fen_stump_b_${s}`, [16, 13]],
    [`scenery/fen_rock_a_${s}`, [14, 9]], [`scenery/fen_rock_b_${s}`, [9, 7]],
  ])) as Record<string, readonly [number, number]>,
  ...ROOM_SIZE,
};

/** A sprite at `scale` (a CSS length multiplier on its art pixels, e.g. "var(--u)"), or its empty box if absent. */
export function sprite(doc: Document, kind: Kind, id: string, className = '', scale = 'var(--u)'): HTMLElement {
  const [w, h] = SIZE[`${kind}/${id}`] ?? [16, 16];
  const style = `width:calc(${w}px * ${scale});height:calc(${h}px * ${scale})`;
  const holder = el(doc, 'span', `sprite ${className}`);
  holder.setAttribute('style', style);
  const img = doc.createElement('img');
  img.alt = '';
  img.draggable = false;
  img.src = artUrl(kind, id);
  img.addEventListener('error', () => {
    img.remove();
    holder.classList.add('missing');
  });
  holder.append(img);
  return holder;
}

/** The 9-slice frames CSS draws controls and panels with (`--f-<name>`), from the cut set's `frames` kind. */
const FRAMES = ['live', 'live_hi', 'alert', 'idle', 'dark', 'tray', 'paper', 'paper_live', 'pb', 'pb_idle', 'ink', 'day', 'rumour', 'pin', 'sheet_paper', 'sheet_wood', 'wood',
  'sheet_hearth', 'hearth', 'hearth_live', 'herb', 'char', 'wet', 'lit'];

/** The art CSS paints (tiles, fog, the candle strips, the window's backdrops, the frames), as custom properties. */
export function artVars(): Record<string, string> {
  const css = (kind: Kind, id: string): string => `url(${artUrl(kind, id)})`;
  const vars: Record<string, string> = {
    '--art-planks': css('tiles', 'planks'),
    '--art-front': css('tiles', 'counter_front'),
    '--art-fog1': css('scenery', 'fog1'),
    '--art-fog2': css('scenery', 'fog2'),
    '--art-view_day': css('scenery', 'view_day'),
    '--art-view_dusk': css('scenery', 'view_dusk'),
    '--art-pin_head': css('frames', 'pin_head'),
    '--art-stain_a': css('paper', 'stain_a'),
    '--art-fire': css('anim', 'fire'),
    '--art-stove': css('anim', 'stove'),
    '--art-hearth': css('tiles', 'hearth'),
    '--art-room-wall': css('room', 'wall'),
    '--art-room-beam': css('room', 'beam'),
    '--art-room-top': css('room', 'counter_top'),
    '--art-room-log': css('room', 'log_wall'),
  };
  for (const n of [0, 1, 2, 3]) vars[`--art-candle_${n}`] = css('anim', `candle_${n}`);
  for (const name of FRAMES) vars[`--f-${name}`] = css('frames', name);
  return vars;
}

/** Sets the art's custom properties on an element, once for the whole page: every layer and sheet inherits them. */
export function applyArt(root: HTMLElement): void {
  for (const [name, value] of Object.entries(artVars())) root.style.setProperty(name, value);
}
