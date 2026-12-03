// The wall calendar as a sheet laid over the counter: opened from the edge shelf, closed by its button or Escape. Under
// the leaves, the waits the calendar offers (time/wait-panel.ts).
import './counter.css';
import { getSchedule } from '../api';
import type { PageState, StateStack } from '../shell/stack';
import { drawCalendar } from './calendar';
import { el } from './dom';
import type { Counter } from './facts';
import { applyScale, scaleFor } from './scale';
import type { Send } from './talk/choices';
import { drawWaits } from './time/wait-panel';
import { loadOptions } from './time/waits';
import { actionButton, sheetOf } from '../actions/vocabulary';

export class CalendarSheet implements PageState {
  trace() { return { screen: 'calendar' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private open = false;

  constructor(private readonly stack: StateStack, private readonly counter: Counter | null, private readonly send: Send) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    this.open = true;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = actionButton(doc, 'close', {}, 'obj close', () => this.stack.pop());
    const head = el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Calendar'), close);
    const week = this.counter === null ? el(doc, 'div', 'cal') : drawCalendar(doc, this.counter, []);
    const sheet = sheetOf(el(doc, 'div', 'sheet', head, week));
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
    if (this.counter !== null) void this.addWaits(doc, sheet, week, this.counter);
  }

  /** The rows appear once the preview of each is known, so none is offered that the rules would refuse; the week's
  squares are redrawn from the API's schedule then (or from the days the waits name, when it cannot be had). */
  private async addWaits(doc: Document, sheet: HTMLElement, week: HTMLElement, counter: Counter): Promise<void> {
    const [options, schedule] = await Promise.all([loadOptions(counter.saveId), getSchedule(counter.saveId)]);
    if (!this.open) return;
    week.replaceWith(drawCalendar(doc, counter, options, schedule.ok ? schedule.value : null));
    sheet.append(drawWaits(doc, counter.saveId, options, counter.ledger, counter.wall, this.send));
  }

  exit(): void {
    this.open = false;
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
