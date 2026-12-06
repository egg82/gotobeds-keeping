// A ring's own screen, laid over the back room by a renewal or a one-tap releasing: the ring as it hangs, what the working
// costs on a card, and the one action that does it. The wall and the choices row only open it, so nothing is paid by a
// tap that did not show its price first. "Not yet" has the focus, so a stray Enter pays nothing.
import type { PageState, StateStack } from '../shell/stack';
import { actionButton, sheetOf, type ActionId } from '../actions/vocabulary';
import { el } from '../counter/dom';
import { priceEl, type Part } from '../counter/figure';
import { applyScale, scaleFor } from '../counter/scale';
import type { BackRoom, ReleaseFacts, RenewFacts, RingFacts } from './facts';
import { drawRing } from './wall';

export interface RingScreen {
  /** The ring as the wall hangs it; null when the room no longer hangs it. */
  ring: RingFacts | null;
  title: string;
  /** What the card says besides the price: whose it is, when it falls due, who comes back. */
  notes: string[];
  price: Part[];
  /** The sheet's one action: "Tie it again" for a renewal, "Unhook the charm" for a releasing. */
  action: Extract<ActionId, 'tie_again' | 'unhook_charm'>;
}

/** A slack ring's renewal: the ring, its last day and what renewing it costs. */
export function renewScreen(room: BackRoom, renew: RenewFacts): RingScreen {
  return { ring: room.rings.find((r) => r.ring === renew.ring) ?? null, title: renew.title,
    notes: [`Asked by ${renew.who}`, renew.due], price: renew.price, action: 'tie_again' };
}

/** A one-tap releasing: the ring it unhooks from, who it is for, and the morning it costs. */
export function releaseScreen(room: BackRoom, work: ReleaseFacts): RingScreen {
  return { ring: room.rings.find((r) => r.ring === work.ring) ?? null, title: work.title,
    notes: [[work.who, work.due].filter((s) => s !== '').join(' · '), work.later].filter((s) => s !== ''), price: work.price,
    action: 'unhook_charm' };
}

export class RingSheet implements PageState {
  trace() { return { screen: 'ring_sheet' }; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private doc: Document | undefined;

  /** `act` sends the working from `control`; the room closes this sheet when it is done. */
  constructor(private readonly stack: StateStack, private readonly screen: RingScreen,
    private readonly act: (control: HTMLButtonElement) => void) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    this.doc = doc;
    const { ring, title, notes, price, action } = this.screen;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const keep = actionButton(doc, 'not_yet', {}, 'obj', () => this.stack.pop());
    const go = actionButton(doc, action, {}, 'obj end-go', (b) => this.act(b));
    const card = el(doc, 'div', 'ring-card', ...notes.map((n) => el(doc, 'span', 'k', n)), priceEl(doc, price));
    card.setAttribute('aria-label', 'What it costs');
    layer.append(sheetOf(el(doc, 'div', 'sheet ring-sheet', el(doc, 'b', 'sheet-title', title),
      ...(ring === null ? [] : [drawRing(doc, { ...ring, renew: null })]), card, el(doc, 'div', 'wait-foot', keep, go))));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    keep.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) this.doc?.removeEventListener('keydown', this.onKey);
  }
}
