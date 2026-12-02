// The controls every working shares, from the vocabulary: the way back to the room (leaving without committing, or after a
// guided First's walk-through), and the commit control the working's own `control` helper draws.
import { actionButton, labelOf, region, tag, type ActionId } from './vocabulary';

/** Where a working goes back to. */
export type Room = 'counter' | 'back room';

/** Leaving without committing: inert with `back` null (a guided First, or a commit in flight). `key` lets focus come back
 * to it on a redraw. */
export function leaveButton(doc: Document, room: Room, back: (() => void) | null): HTMLButtonElement {
  const button = actionButton(doc, 'back_to_room', { room }, 'obj back', back);
  button.dataset['key'] = 'back';
  return button;
}

/** Labels and tags the commit control a working draws with its own `control` helper (lit, allowed or inert by its rules). */
export function commitControl(id: ActionId, draw: (label: string) => HTMLButtonElement): HTMLButtonElement {
  return tag(draw(labelOf(id)), id);
}

/** After a guided First's walk-through: the one control, lit, that goes back to `room`. */
export function doneButton(doc: Document, room: Room, back: () => void): HTMLButtonElement {
  const button = actionButton(doc, 'back_to_room', { room }, 'obj target leave', back);
  button.dataset['key'] = 'leave';
  return button;
}

/** Marks a working's foot (or its done box) as the working region. */
export function workingRegion<T extends HTMLElement>(node: T): T {
  return region(node, 'working');
}
