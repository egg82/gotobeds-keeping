// The wall calendar as a sheet laid over the counter: opened from the edge shelf, closed by its button or Escape. Under
// the leaves, the waits the calendar offers (time/wait-panel.ts). It keeps which wait's costs are open.
import './counter.css';
import { getSchedule, type Screen } from '../api';
import type { PageState, StateStack } from '../shell/stack';
import { drawCalendar } from './calendar';
import { el } from './dom';
import type { Counter } from './facts';
import { applyScale, scaleFor } from './scale';
import type { Send } from './talk/choices';
import { DOWN_LINE } from './talk/play';
import { drawWaits } from './time/wait-panel';
import { loadOptions } from './time/waits';
import { actionButton, sheetOf } from '../actions/vocabulary';

export class CalendarSheet implements PageState {
  trace() { return { screen: 'calendar' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private open = false;

  /** `wait`: the wait whose costs a reload found open, shown again once the waits are known. */
  constructor(private readonly stack: StateStack, private readonly counter: Counter | null, private readonly send: Send,
    private wait: string | null = null) {}

  keep(): Screen {
    return { screen: 'calendar', wait: this.wait };
  }

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    this.open = true;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const close = actionButton(doc, 'close', {}, 'obj close', () => this.stack.pop());
    const head = el(doc, 'div', 'sheet-head', el(doc, 'b', '', 'Calendar'), close);
    const week = this.counter === null ? el(doc, 'div', 'cal') : drawCalendar(doc, this.counter, []);
    const sheet = sheetOf(el(doc, 'div', 'sheet calendar-sheet', head, week));
    layer.append(sheet);
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    close.focus();
    if (this.counter !== null) void this.addWaits(doc, sheet, week, this.counter);
  }

  /** The rows appear once the preview of each is known, so none is offered that the rules would refuse; the week's
  squares are redrawn from the API's schedule then (or from the days the waits name, when it cannot be had). */
  private async addWaits(doc: Document, sheet: HTMLElement, week: HTMLElement, counter: Counter): Promise<void> {
    let unread = false;
    const [options, schedule] = await Promise.all([loadOptions(counter.saveId, fetch, () => { unread = true; }), getSchedule(counter.saveId)]);
    if (!this.open) return;
    // Neither came: the week drawn so far would stand as a placeholder for good.
    if (options.length === 0 && !schedule.ok) return week.replaceWith(el(doc, 'p', 'notice', DOWN_LINE));
    week.replaceWith(drawCalendar(doc, counter, options, schedule.ok ? schedule.value : null));
    // Said under the week, and a kept wait stays kept for the next opening.
    if (unread) return void sheet.append(el(doc, 'p', 'notice', DOWN_LINE));
    const opened = { wait: this.wait, moved: (wait: string | null) => {
      if (wait === this.wait) return;
      this.wait = wait;
      this.stack.kept();
    } };
    sheet.append(drawWaits(doc, counter.saveId, options, counter.ledger, counter.wall, counter.day.number, this.send, fetch, opened));
  }

  exit(): void {
    this.open = false;
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
