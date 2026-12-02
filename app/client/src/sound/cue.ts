// A line's sound cue, keyed on its span's `cue` field (never its words): the slip calls `cueLine` as it shows a line,
// and the soundscape plays the cue's one-shot (`CUE_SHOTS`) if sound is on. Each line object is heard once, so a
// redraw of the same reading never repeats it.
import { CUE_SHOTS } from './mix';

export const CUE_EVENT = 'gotobeds:cue';

const heard = new WeakSet<object>();

export function cueLine(doc: Document, line: object, cue: string | null): void {
  if (cue === null || !(cue in CUE_SHOTS) || heard.has(line)) return;
  heard.add(line);
  doc.dispatchEvent(new CustomEvent(CUE_EVENT, { detail: cue }));
}
