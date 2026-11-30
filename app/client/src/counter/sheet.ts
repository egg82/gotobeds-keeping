// The wall calendar as a sheet laid over the counter: opened from the edge shelf, closed by its button or Escape.
import './counter.css';
import type { PageState, StateStack } from '../shell/stack';
import { drawCalendar } from './calendar';
import { el } from './dom';
import type { Counter } from './facts';
import { applyScale, scaleFor } from './scale';

export class CalendarSheet implements PageState {
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  constructor(private readonly stack: StateStack, private readonly counter: Counter | null) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = el(doc, 'button', 'obj close', 'Close');
    close.type = 'button';
    close.addEventListener('click', () => this.stack.pop());
    const head = el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Calendar'), close);
    layer.append(el(doc, 'div', 'sheet', head, drawCalendar(doc, this.counter)));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
