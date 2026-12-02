// How a working's guided First ends: its one closing line, and the one control that goes back to the room.
import { el } from '../counter/dom';
import { doneButton, workingRegion } from '../actions/working';

export function doneBox(doc: Document, line: string, back: () => void): HTMLElement {
  const box = workingRegion(el(doc, 'div', 'th-guide done', el(doc, 'p', 'now', line), doneButton(doc, 'back room', back)));
  box.setAttribute('role', 'status');
  return box;
}
