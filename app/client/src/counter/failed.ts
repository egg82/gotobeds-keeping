import { el } from './dom';
import { FAILED_LINE } from './talk/play';

/** Says why a command was not played, with no shake, since nothing was refused: over a work surface or the room, or, when
 * the `control` pressed is in a sheet, inside the sheet, above that control's row, so it covers nothing. */
export function sayFailed(layer: HTMLElement, line = FAILED_LINE, control: HTMLElement | null = null): void {
  layer.querySelector('.failed-said')?.remove();
  const note = el(layer.ownerDocument, 'p', 'notice failed-said', line);
  note.setAttribute('role', 'alert');
  const row = control?.closest('.sheet') != null ? control.parentElement : null;
  if (row === null) return void layer.append(note);
  let first = control as Element;
  while (first.previousElementSibling?.tagName === 'BUTTON') first = first.previousElementSibling;
  row.insertBefore(note, first);
  note.scrollIntoView?.({ block: 'nearest' });
}

/** Says `line` on the sheet `control` was pressed on, when that lies over `under` and is still in the page; false when
 * it does not, and the line belongs to `under`. */
export function saidOver(control: HTMLElement | null, under: HTMLElement | undefined, line: string): boolean {
  const over = control?.closest<HTMLElement>('.layer');
  if (over == null || over === under || !over.isConnected) return false;
  sayFailed(over, line, control);
  return true;
}
