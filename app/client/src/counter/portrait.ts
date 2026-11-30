// The customer at the counter, drawn large. No visits exist yet, so the portrait is an empty frame of the same size:
// when a visitor arrives from state the layout does not move.
import { el } from './dom';
import { sprite } from './art';
import type { Visitor } from './facts';

export function drawPortrait(doc: Document, visitor: Visitor | null): HTMLElement {
  const frame = el(doc, 'div', visitor === null ? 'portrait empty' : 'portrait');
  if (visitor === null) {
    frame.setAttribute('aria-hidden', 'true');
    frame.append(el(doc, 'span', 'sprite face-box'));
    return frame;
  }
  const face = sprite(doc, 'faces', visitor.face, 'face');
  face.setAttribute('role', 'img');
  face.setAttribute('aria-label', visitor.name);
  frame.append(face);
  return frame;
}
