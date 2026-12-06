// The window as its own sheet, opened from the edge shelf (the mock-up's section 6): the same layered view as the
// window's glass, larger, in a wooden pane, each causeway post numbered from the shop outward. Closed by its button or
// Escape. It draws the hour, the sky and the figure the counter already holds, so opening it asks the server nothing.
import type { Screen } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { el } from '../dom';
import type { Counter } from '../facts';
import { hourOf } from '../room/hour';
import { skyOf } from '../room/season';
import { applyScale, scaleFor } from '../scale';
import { drawView } from './window';
import { actionButton, sheetOf } from '../../actions/vocabulary';

/** The backdrop's size in its own pixels: the pane's view scale is the whole number that makes it cover the pane. */
export const BACKDROP = 128;

export function viewScale(width: number, height: number): number {
  return Math.max(1, Math.ceil(Math.max(width, height) / BACKDROP));
}

export class WindowSheet implements PageState {
  trace() { return { screen: 'window' }; }
  keep(): Screen { return { screen: 'window' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  constructor(private readonly stack: StateStack, private readonly counter: Counter) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = actionButton(doc, 'close', {}, 'obj close', () => this.stack.pop());
    const head = el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Out of the window'), close);
    const sky = skyOf(this.counter.day);
    const view = drawView(doc, hourOf(this.counter.slot), sky, { chalk: null, figures: this.counter.figures, labelled: true });
    const pane = el(doc, 'div', 'wv-pane', view);
    pane.dataset['season'] = sky.season ?? '';
    pane.dataset['weather'] = sky.weather ?? '';
    pane.setAttribute('role', 'img');
    pane.setAttribute('aria-label', 'The causeway from the window, its posts numbered from the shop outward');
    layer.append(sheetOf(el(doc, 'div', 'sheet window-sheet', head, pane)));
    pane.style.setProperty('--vk', String(viewScale(pane.clientWidth, pane.clientHeight)));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
