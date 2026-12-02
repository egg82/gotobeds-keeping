// The confirmation before a slot ends: what it lets go and what lapses, as the API's preview says, then the one button
// that does it. "Not yet" is first in reach and takes the focus, so a stray Enter keeps the slot. The front room's last-hour
// sit ends the slot the same way, so it opens this sheet with the preview the state already carries (`idle.ends`).
import { getEndSlotPreview, type EndSlotPreviewView } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { el } from '../dom';
import type { Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { lapseLines, letGoLines } from './letgo';
import { passingText } from './waits';

function list(doc: Document, className: string, rows: string[], heading?: string): HTMLElement {
  const box = el(doc, 'div', className);
  if (heading !== undefined) box.append(el(doc, 'b', 'k', heading));
  box.append(el(doc, 'ul', 'let-go', ...rows.map((row) => el(doc, 'li', '', row))));
  return box;
}

/** The last-hour sit, as this sheet confirms it: the command it sends, and the preview of what it lets go. */
export type Sit = { hours: number; preview: EndSlotPreviewView };

export class EndSheet implements PageState {
  trace() { return { screen: 'end_slot' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private open = false;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly send: Send,
    private readonly fetcher: typeof fetch = fetch, private readonly sit: Sit | null = null) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    const slot = this.counter.slot.label.toLowerCase();
    this.open = true;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const keep = el(doc, 'button', 'obj', 'Not yet');
    keep.type = 'button';
    keep.addEventListener('click', () => this.stack.pop());
    const { sit } = this;
    const end = el(doc, 'button', 'obj end-go', sit === null ? `End ${slot}` : `Sit out the ${slot}`);
    end.type = 'button';
    end.addEventListener('click', () => (sit === null ? this.send('end_slot', {}, end) : this.send('wait', { hours: sit.hours }, end)));
    const said = el(doc, 'div', 'let-go-said');
    const title = sit === null ? `End the ${slot}?` : `Sit out the ${slot}?`;
    layer.append(el(doc, 'div', 'sheet end-sheet', el(doc, 'b', 'sheet-title', title), said, el(doc, 'div', 'wait-foot', keep, end)));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    keep.focus();
    void this.say(doc, said);
  }

  /** The lines appear once the preview is known; if the api cannot say, the sheet says nothing and the button still works. */
  private async say(doc: Document, into: HTMLElement): Promise<void> {
    const got = this.sit === null ? await getEndSlotPreview(this.counter.saveId, this.fetcher) : { ok: true as const, value: this.sit.preview };
    if (!this.open || !got.ok) return;
    into.append(list(doc, 'let-go-ahead', letGoLines(got.value)));
    const passing = passingText(got.value.passing);
    if (passing.length > 0) into.append(list(doc, 'wait-list', passing, 'Passing'));
    const lapses = lapseLines(got.value);
    if (lapses.length > 0) into.append(list(doc, 'wait-list', lapses, 'Lapses'));
  }

  exit(): void {
    this.open = false;
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
