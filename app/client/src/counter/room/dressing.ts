// The room's dressing: the piece the server says stands in each of the room's places (the state's `dressing`, keyed on
// the save's story, never on text). A place the state does not name draws `fallback`: that is the room before there is
// a save to draw from. A place named with null draws nothing.
import { sprite, type Kind } from '../art';
import { el } from '../dom';

export type Dressing = Record<string, string | null>;

/** The pieces cut outside the room's own kind; every other piece is `room/<id>`. */
const KIND: Record<string, Kind> = { lantern: 'icons', sill_thaw: 'scenery', sill_green: 'scenery', sill_harvest: 'scenery' };

/** The pieces that are one cut file set down twice, side by side: Lettice's two cups are the one mug. */
const PAIRED: Record<string, string> = { two_cups: 'mug' };

/** The piece standing in `place`, or null when nothing does. */
export function pieceAt(dressing: Dressing | null, place: string, fallback: string | null): string | null {
  const named = dressing?.[place];
  return named === undefined ? fallback : named;
}

/** The kind and id of the cut file a piece draws. */
export function artOf(piece: string): [Kind, string] {
  return [KIND[piece] ?? 'room', PAIRED[piece] ?? piece];
}

/** The piece in `place` at `scale` with `cls` beside its own class, or nothing. Its id rides on `data-piece`. */
export function placed(doc: Document, dressing: Dressing | null, place: string, fallback: string | null, cls: string,
  scale = 'var(--ru)'): HTMLElement[] {
  const piece = pieceAt(dressing, place, fallback);
  if (piece === null) return [];
  const [kind, id] = artOf(piece);
  const art = piece in PAIRED ? el(doc, 'span', `pair ${cls}`, sprite(doc, kind, id, '', scale), sprite(doc, kind, id, '', scale))
    : sprite(doc, kind, id, cls, scale);
  art.dataset['place'] = place;
  art.dataset['piece'] = piece;
  return [art];
}
