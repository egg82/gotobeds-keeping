// How a working's guided First ends: its one closing line, and the one control that goes back to the room.
import { el } from '../counter/dom';
import { doneButton, workingRegion, type Room } from '../actions/working';

export function doneBox(doc: Document, line: string, back: () => void, room: Room = 'back room'): HTMLElement {
  const box = workingRegion(el(doc, 'div', 'th-guide done', el(doc, 'p', 'now', line), doneButton(doc, room, back)));
  box.setAttribute('role', 'status');
  return box;
}
