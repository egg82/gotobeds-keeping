// The customer at the counter, drawn large in a fixed frame so the layout never moves between visitors. A person with
// no portrait, or whose portrait is not on the assets volume, is an empty box: the page never draws a face itself.
import type { PersonView } from '../api';
import { el } from './dom';
import { sprite } from './art';

/** Portrait beats the page knows how to show, keyed on a span's `cue` field. Unknown cues show nothing. */
const CUES = new Set(['yawn']);

/** The class that plays a cue on the portrait, or null for a cue the page does not know. */
export function cueClass(cue: string | null): string | null {
  return cue !== null && CUES.has(cue) ? `cue-${cue}` : null;
}

export function drawPortrait(doc: Document, person: PersonView | null, cue: string | null = null): HTMLElement {
  const frame = el(doc, 'div', 'portrait');
  const beat = cueClass(cue);
  if (person === null || person.portrait === null) {
    frame.classList.add('empty');
    frame.setAttribute('aria-hidden', 'true');
    frame.append(el(doc, 'span', 'sprite face-box'));
    return frame;
  }
  const face = sprite(doc, 'faces', person.portrait, 'face');
  face.style.width = face.style.height = '100%'; // every face fills the frame, whatever its cut size; the frame sets the size
  face.setAttribute('role', 'img');
  face.setAttribute('aria-label', person.name);
  if (beat !== null) {
    face.classList.add(beat);
    frame.dataset['cue'] = cue ?? '';
  }
  frame.append(face);
  return frame;
}
