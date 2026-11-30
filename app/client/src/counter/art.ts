// The bought art is served by the web pods from the assets volume at /assets/<kind>/<id>.png and never bundled
// (docs/engineering.md, "Assets"). Without the volume every request is a 404: a sprite then becomes an empty box of
// its own size, so the room keeps its shape and shows no broken-image icons.
import { el } from './dom';

export type Kind = 'anim' | 'faces' | 'props' | 'scenery' | 'tiles';

export function artUrl(kind: Kind, id: string): string {
  return `/assets/${kind}/${id}.png`;
}

/** Natural size in art pixels of every cut file the counter uses (the cut set's manifest has the rest). */
export const SIZE: Record<string, readonly [number, number]> = {
  'faces/bryony': [46, 48], 'faces/coldhythe': [48, 48], 'faces/kit': [48, 48], 'faces/lettice': [43, 48],
  'faces/nan': [48, 48], 'props/door': [16, 28], 'props/mug': [7, 7], 'props/window_frame': [14, 14],
  'props/wallshelf_a': [14, 9], 'props/wallshelf_b': [14, 9], 'props/bottles_brown': [10, 14],
  'props/book_closed': [9, 12], 'props/bookcase': [64, 52], 'props/herb_cabinet': [16, 32], 'scenery/post': [4, 12], 'scenery/reeds': [24, 31], 'scenery/fen_tuft_a': [9, 14],
  'scenery/fen_tuft_b': [16, 16], 'scenery/fen_tree': [14, 27], 'scenery/fen_stump_a': [14, 14],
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

/** The art CSS paints (tiles, fog, the candle strips), as custom properties for the room that uses them. */
export function artVars(): Record<string, string> {
  const css = (kind: Kind, id: string): string => `url(${artUrl(kind, id)})`;
  return {
    '--art-wall': css('tiles', 'wall'),
    '--art-planks': css('tiles', 'planks'),
    '--art-front': css('tiles', 'counter_front'),
    '--art-fog1': css('scenery', 'fog1'),
    '--art-fog2': css('scenery', 'fog2'),
    '--art-candle_0': css('anim', 'candle_0'),
    '--art-candle_1': css('anim', 'candle_1'),
    '--art-candle_3': css('anim', 'candle_3'),
  };
}
