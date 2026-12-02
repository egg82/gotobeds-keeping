// How a working's guided First ends: its one closing line, and the one control that goes back to the room.
import { el } from '../counter/dom';

export function doneBox(doc: Document, line: string, back: () => void): HTMLElement {
  const go = el(doc, 'button', 'obj target leave', 'Back to the back room');
  go.type = 'button';
  go.dataset['key'] = 'leave';
  go.addEventListener('click', back);
  const box = el(doc, 'div', 'th-guide done', el(doc, 'p', 'now', line), go);
  box.setAttribute('role', 'status');
  return box;
}
