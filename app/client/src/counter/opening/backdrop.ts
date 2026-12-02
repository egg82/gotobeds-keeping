// The picture behind an opening line. The counter is the room beneath the opening's layer, dimmed by it, so a counter line
// draws nothing; a window line lays the window sheet's causeway view over the whole layer, the fog drifting as it does
// at the window, with nobody on a post.
import { el } from '../dom';
import type { Counter } from '../facts';
import { hourOf } from '../room/hour';
import { skyOf } from '../room/season';
import { drawView } from '../window';
import { viewScale } from '../window-sheet';

export function drawBackdrop(doc: Document, counter: Counter, backdrop: string | null): HTMLElement | null {
  if (backdrop !== 'window') return null;
  const sky = skyOf(counter.day);
  const pane = el(doc, 'div', 'wv-pane opening-view', drawView(doc, hourOf(counter.slot), sky, { chalk: null, figures: [] }));
  pane.dataset['season'] = sky.season ?? '';
  pane.dataset['weather'] = sky.weather ?? '';
  pane.setAttribute('aria-hidden', 'true');
  return pane;
}

/** The view's whole-number scale needs the pane's size, so it is set once the pane is in the page. */
export function fitBackdrop(pane: HTMLElement | null): void {
  pane?.style.setProperty('--vk', String(viewScale(pane.clientWidth, pane.clientHeight)));
}
