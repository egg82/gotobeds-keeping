// Days passing, shown plainly: the calendar's pages turn one by one for each day a wait went through, then one line in
// the shop's voice. Never a system message; the player closes it, nothing here is timed.
import type { DayView, LineView } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { el } from '../dom';
import { dayText } from '../facts';
import { skyOf, skyText } from '../room/season';
import { applyScale, scaleFor } from '../scale';
import { actionButton, sheetOf } from '../../actions/vocabulary';

/** The shop's line when the days have passed: one for a single day, one for more. Picked by how many days passed. */
export const SHOP_LINES = {
  one: 'The candle burns down and is changed. Morning comes in grey.',
  several: 'The candle is changed more than once. The fog stays on the lane the whole while.',
} as const;

/** The line under the pages: the content's own (a chapter skip's) when the command brought one, else by the count. */
export function shopLine(passed: DayView[], passing: LineView[] = []): string {
  if (passing.length > 0) return passing.map((l) => l.spans.map((s) => s.text).join('')).join(' ');
  return passed.length === 1 ? SHOP_LINES.one : SHOP_LINES.several;
}

function page(doc: Document, day: DayView, index: number): HTMLElement {
  const leaf = el(doc, 'li', 'leaf turning', el(doc, 'b', 'weekday', dayText(day)));
  leaf.style.setProperty('--i', String(index));
  const sky = skyOf(day);
  const season = skyText(sky);
  if (season !== null) {
    leaf.dataset['season'] = sky.season ?? '';
    leaf.append(el(doc, 'span', 'season', season));
  }
  if (day.village_names.length > 0) leaf.append(el(doc, 'span', 'village', day.village_names.join(', ')));
  if (day.feast !== null) leaf.append(el(doc, 'span', 'feast', day.feast.name));
  return leaf;
}

export class PassedSheet implements PageState {
  trace() { return { screen: 'days_passed' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;

  /** `closed` runs when the player closes the pages (not when the stack clears them away). */
  constructor(private readonly stack: StateStack, private readonly passed: DayView[], private readonly passing: LineView[] = [],
    private readonly closed: () => void = () => undefined) {}

  private close(): void {
    this.closed();
    this.stack.pop();
  }

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const pages = el(doc, 'ol', 'wallcal passed', ...this.passed.map((day, i) => page(doc, day, i)));
    pages.setAttribute('aria-label', 'Days gone by');
    const line = el(doc, 'p', 'shop-line passing', shopLine(this.passed, this.passing));
    line.style.setProperty('--i', String(this.passed.length));
    const on = actionButton(doc, 'close', {}, 'obj', () => this.close());
    layer.append(sheetOf(el(doc, 'div', 'sheet passed-sheet', pages, line, el(doc, 'div', 'wait-foot', on))));
    this.onKey = (e) => { if (e.key === 'Escape') this.close(); };
    doc.addEventListener('keydown', this.onKey);
    on.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
