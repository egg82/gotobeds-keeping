// The controls every working shares, from the vocabulary: "Back" (leave without committing), the commit control the
// working's own `control` helper draws, and the one way back after a guided First's walk-through.
import { actionButton, labelOf, region, tag, type ActionId } from './vocabulary';

/** "Back": inert with `back` null (a guided First, or a commit in flight). `key` lets focus come back to it on a redraw. */
export function leaveButton(doc: Document, back: (() => void) | null): HTMLButtonElement {
  const button = actionButton(doc, 'leave_working', {}, 'obj back', back);
  button.dataset['key'] = 'back';
  return button;
}

/** Labels and tags the commit control a working draws with its own `control` helper (lit, allowed or inert by its rules). */
export function commitControl(id: ActionId, draw: (label: string) => HTMLButtonElement): HTMLButtonElement {
  return tag(draw(labelOf(id)), id);
}

/** After a guided First's walk-through: the one control, lit, that goes back to `room`. */
export function doneButton(doc: Document, room: 'counter' | 'back room', back: () => void): HTMLButtonElement {
  const button = actionButton(doc, 'back_after_working', { room }, 'obj target leave', back);
  button.dataset['key'] = 'leave';
  return button;
}

/** Marks a working's foot (or its done box) as the working region. */
export function workingRegion<T extends HTMLElement>(node: T): T {
  return region(node, 'working');
}
