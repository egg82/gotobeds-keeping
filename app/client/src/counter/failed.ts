import { el } from './dom';
import { FAILED_LINE } from './talk/play';

/** Says over a work surface that the server failed on its commit: a line, with no shake, since nothing was refused. */
export function sayFailed(layer: HTMLElement): void {
  const note = el(layer.ownerDocument, 'p', 'notice', FAILED_LINE);
  note.setAttribute('role', 'alert');
  layer.append(note);
}
