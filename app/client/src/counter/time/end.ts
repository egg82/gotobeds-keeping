// The confirmation before a slot ends: what it lets go and what lapses, as the API's preview says, then the one button
// that does it. "Not yet" is first in reach and takes the focus, so a stray Enter keeps the slot. It is asked only when
// ending lets something go (the preview's `lets_go`); with nothing to lose the slot ends as asked.
import { getEndSlotPreview, type EndSlotPreviewView, type Screen } from '../../api';
import type { PageState, StateStack } from '../../shell/stack';
import { el } from '../dom';
import { partsEl, type Part } from '../figure';
import { landingFill, type Counter } from '../facts';
import { applyScale, scaleFor } from '../scale';
import type { Send } from '../talk/choices';
import { lapseLines, letGoLines } from './letgo';
import { lapseList } from './lapse-list';
import { passingText } from './waits';
import { actionButton, sheetOf } from '../../actions/vocabulary';

function list(doc: Document, className: string, rows: Part[], heading?: string): HTMLElement {
  const box = el(doc, 'div', className);
  if (heading !== undefined) box.append(el(doc, 'b', 'k', heading));
  box.append(el(doc, 'ul', 'let-go', ...rows.map((row) => el(doc, 'li', '', ...partsEl(doc, [row])))));
  return box;
}

/** Ends the slot from `control` (the bar's End, or "Go on" when the slot is done): at once when the preview says ending
 * lets nothing go, else through the sheet, which shows that preview. If the api cannot say, the sheet asks. `current` says
 * whether `counter` is still the one drawn once the preview is back; if not, the answer is for another slot and is dropped, as
 * it is when the player has left the screen it was asked from. */
export async function endSlot(stack: StateStack, counter: Counter, send: Send, control: HTMLElement,
  current: () => boolean = () => true, fetcher: typeof fetch = fetch): Promise<void> {
  const over = stack.top();
  const got = await getEndSlotPreview(counter.saveId, fetcher);
  if (!current() || stack.top() !== over) return;
  if (got.ok && !got.value.lets_go) send('end_slot', {}, control, counter.commands);
  else stack.push(new EndSheet(stack, counter, send, got.ok ? got.value : null, fetcher));
}

/** The End press as a hand takes it: one preview asked at a time while `idle()` holds, and its answer dropped when `counter()`
 * is no longer the one it was asked for. */
export function endAsker(stack: () => StateStack, counter: () => Counter | null, idle: () => boolean, send: Send): (control: HTMLElement) => void {
  let asking = false;
  return (control) => {
    const asked = counter();
    if (asked === null || asking || !idle()) return;
    asking = true;
    void endSlot(stack(), asked, send, control, () => counter() === asked).finally(() => { asking = false; });
  };
}

export class EndSheet implements PageState {
  trace() { return { screen: 'end_slot' }; }
  keep(): Screen { return { screen: 'end_slot' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private open = false;

  constructor(private readonly stack: StateStack, private readonly counter: Counter, private readonly send: Send,
    private readonly preview: EndSlotPreviewView | null = null, private readonly fetcher: typeof fetch = fetch) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    const slot = this.counter.slot.label.toLowerCase();
    this.open = true;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const keep = actionButton(doc, 'not_yet', {}, 'obj', () => this.stack.pop());
    const end = actionButton(doc, 'end_slot_go', { slot, ...landingFill(this.counter) }, 'obj end-go', (b) => this.send('end_slot', {}, b, this.counter.commands));
    const said = el(doc, 'div', 'let-go-said');
    const title = `End the ${slot}?`;
    layer.append(sheetOf(el(doc, 'div', 'sheet end-sheet', el(doc, 'b', 'sheet-title', title), said, el(doc, 'div', 'wait-foot', keep, end))));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    keep.focus();
    void this.say(doc, said);
  }

  /** The lines appear once the preview is known; if the api cannot say, the sheet says nothing and the button still works. */
  private async say(doc: Document, into: HTMLElement): Promise<void> {
    const got = this.preview === null ? await getEndSlotPreview(this.counter.saveId, this.fetcher) : { ok: true as const, value: this.preview };
    if (!this.open || !got.ok) return;
    into.append(list(doc, 'let-go-ahead', letGoLines(got.value, this.counter.slot)));
    if (got.value.skip_line !== null) into.append(el(doc, 'p', 'skip-line', ...passingText([got.value.skip_line])));
    const passing = passingText(got.value.passing);
    if (passing.length > 0) into.append(list(doc, 'wait-list', passing, 'Passing'));
    const lapses = lapseLines(got.value);
    if (lapses.length > 0) into.append(lapseList(doc, lapses));
  }

  exit(): void {
    this.open = false;
    if (this.onKey !== undefined) document.removeEventListener('keydown', this.onKey);
  }
}
