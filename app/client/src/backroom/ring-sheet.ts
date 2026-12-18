// A ring's own screen, laid over the back room by a renewal or a one-tap releasing: the ring as it hangs, what the working
// costs on a card, and the one action that does it. The wall and the choices row only open it, so nothing is paid by a
// tap that did not show its price first. "Not yet" has the focus, so a stray Enter pays nothing.
import '../threading/threading.css';
import '../unthreading/unthreading.css';
import type { Screen, UnthreadingView } from '../api';
import type { PageState, StateStack } from '../shell/stack';
import { actionButton, sheetOf, type ActionId, type Fill } from '../actions/vocabulary';
import { el } from '../counter/dom';
import { priceEl, type Part } from '../counter/figure';
import { applyScale, scaleFor } from '../counter/scale';
import type { BackRoom, ReleaseFacts, RenewFacts, RingFacts } from './facts';
import { drawRing as drawCord } from '../unthreading/draw/ring';
import { liveOf, readingOf } from '../unthreading/reading';
import { drawRing, face } from './wall';

export interface RingScreen {
  /** The ring as the wall hangs it; null when the room no longer hangs it. */
  ring: RingFacts | null;
  /** The ring's cord with every charm in its place, from the API; null when none is written, and the ring is drawn as the
   * wall hangs it. */
  cord: UnthreadingView | null;
  /** The place the sheet keeps: a renewal by its ring, a releasing by its visit. */
  kept: Screen;
  title: string;
  /** The shop's line under the ring, saying why there is nothing to decide. */
  line: string | null;
  /** What the card says besides the price: whose it is, when it falls due, who comes back. */
  notes: string[];
  price: Part[];
  /** The cord is a plain picture of the keeping being undone: a releasing that is one-way (`ReleaseWork.one_tap`), where
   * nothing is chosen, so no place is framed, captioned or numbered. */
  plain: boolean;
  /** The sheet's one action: "Tie it again" for a renewal, the words the API sends for a releasing. */
  action: Extract<ActionId, 'tie_again' | 'unthread_sheet'>;
  fill: Fill;
}

/** A slack ring's renewal: the ring, its last day and what renewing it costs. */
export function renewScreen(room: BackRoom, renew: RenewFacts, cord: UnthreadingView | null): RingScreen {
  return { cord, ring: room.rings.find((r) => r.ring === renew.ring) ?? null, kept: { screen: 'ring_sheet', ring: renew.ring }, title: renew.title, line: renew.line,
    notes: [`Asked by ${renew.who}`, renew.due, ...(renew.givesWay === null ? [] : [renew.givesWay])], price: renew.price, plain: false, action: 'tie_again', fill: {} };
}

/** A one-tap releasing: the ring it releases from, who it is for, and the morning it costs. */
export function releaseScreen(room: BackRoom, work: ReleaseFacts, cord: UnthreadingView | null): RingScreen {
  return { cord, ring: room.rings.find((r) => r.ring === work.ring) ?? null, kept: { screen: 'ring_sheet', ring: work.ring, visit: work.visit }, title: work.title, line: work.line,
    notes: [[work.who, work.due].filter((s) => s !== '').join(' · '), work.later].filter((s) => s !== ''), price: work.price,
    plain: work.oneTap, action: 'unthread_sheet', fill: { name: work.action ?? '' } };
}

/** The cord as the releasing surface draws it, every charm at its place, with the kept face inside as the wall's ring shows
 * it; nothing on it acts. The charms a one-tap releasing takes off are drawn crossed and numbered, as a plan pencils them. */
function cordOf(doc: Document, cord: UnthreadingView, ring: RingFacts | null, plain: boolean): HTMLElement {
  const plan = cord.takes_off;
  const hand = { plan, reading: readingOf(cord, plan), hours: cord.hours, live: liveOf(cord), step: null, guided: false, locked: true };
  const drawn = drawCord(doc, { table: cord, hand, act: () => undefined }, plain);
  if (ring !== null) drawn.append(el(doc, 'div', 'ring-face', ...face(doc, ring)));
  return el(doc, 'div', 'un ring-cord', drawn);
}

export class RingSheet implements PageState {
  trace() { return { screen: 'ring_sheet' }; }
  keep(): Screen { return this.screen.kept; }
  readonly covers = false;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private doc: Document | undefined;

  /** `act` sends the working from `control`; the room closes this sheet when it is done. */
  constructor(private readonly stack: StateStack, private readonly screen: RingScreen,
    private readonly act: (control: HTMLButtonElement) => void) {}

  enter(layer: HTMLElement): void {
    const doc = layer.ownerDocument;
    this.doc = doc;
    const { ring, title, line, notes, price, action, fill } = this.screen;
    layer.classList.add('sheet-layer');
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    const keep = actionButton(doc, 'not_yet', {}, 'obj', () => this.stack.pop());
    const go = actionButton(doc, action, fill, 'obj end-go', (b) => this.act(b));
    const card = el(doc, 'div', 'ring-card', ...notes.map((n) => el(doc, 'span', 'k', n)), priceEl(doc, price));
    card.setAttribute('aria-label', 'What it costs');
    layer.append(sheetOf(el(doc, 'div', 'sheet ring-sheet', el(doc, 'b', 'sheet-title', title),
      ...(this.screen.cord !== null ? [cordOf(doc, this.screen.cord, ring, this.screen.plain)] : ring === null ? [] : [drawRing(doc, { ...ring, renew: null })]),
      ...(line === null ? [] : [el(doc, 'p', 'ring-line', line)]), card, el(doc, 'div', 'wait-foot', keep, go))));
    this.onKey = (e) => { if (e.key === 'Escape') this.stack.pop(); };
    doc.addEventListener('keydown', this.onKey);
    keep.focus();
  }

  exit(): void {
    if (this.onKey !== undefined) this.doc?.removeEventListener('keydown', this.onKey);
  }
}
