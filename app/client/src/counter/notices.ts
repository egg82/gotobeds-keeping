// What the counter's surface says when there is no save to draw: a shop that cannot be reached or refuses the save, or
// the button that opens the first one.
import { el } from './dom';
import { openShop, type Loaded } from './load';
import { DOWN_LINE, REFUSED_LINE } from './talk/play';

/** The notice for `loaded`, or the button that opens a first save and hands it to `opened`; null for a counter. */
export function noticeOf(doc: Document, loaded: Loaded, opened: (loaded: Loaded) => void): HTMLElement | null {
  if (loaded.kind === 'closed') return el(doc, 'p', 'notice', DOWN_LINE);
  if (loaded.kind === 'refused') return el(doc, 'p', 'notice', REFUSED_LINE);
  if (loaded.kind !== 'no-save') return null;
  const button = el(doc, 'button', 'open-shop', 'Open the shop');
  button.type = 'button';
  button.addEventListener('click', () => {
    button.disabled = true;
    void openShop().then(opened);
  });
  return button;
}
