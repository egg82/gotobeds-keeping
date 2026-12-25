// The page shell's pushdown state stack (docs/systems/app.md, "Page shell"): the counter, the back room, a minigame's work
// surface, a sheet. Each state draws into its own layer; pushing one lays a layer on top and popping removes it, so
// what lay beneath comes back as it was. A state that `covers` takes the surface alone: the layers beneath leave the page
// until it pops.
// Only the topmost layer is in reach of a tap, the keyboard and a reader: the ones beneath are `inert`, and so is a state
// clearing itself away. A layer that leaves hands the focus back to the control it was laid from (focus.ts).
// The stack also says what the page should sound like: the place the topmost states stand in and the day's weather,
// and tells the trace each state it shows and removes (telemetry.ts). It gathers what each open state keeps of itself
// (`keep`), bottom first, for the save's place, so a reload opens the same screens again.
import type { Screen } from '../api';
import { traceClosed, traceOpened, type Spot } from '../telemetry';
import { returnFocus } from './focus';

/** Where the player stands, for the sound (`sound/mix.ts`): the causeway outside the door, the shop, the back room. */
export type Place = 'outside' | 'shop' | 'back';

export interface Hearing {
  place: Place | null;
  /** The calendar's weather id for the day; null for an ordinary day or none known. */
  weather: string | null;
}

export interface PageState {
  /** Take the layers beneath out of the page while this state is on top (a minigame's work surface); a sheet leaves them
   * showing. */
  readonly covers: boolean;
  /** Set while the state eases away before it removes itself: `top` passes over it, and it says so with
   * `StateStack.reach`. */
  readonly clearing?: boolean;
  /** Draws the state into its own empty layer. */
  enter(layer: HTMLElement): void;
  /** Called once as the state's layer is removed. */
  exit(): void;
  /** Where this state stands and the weather it knows; a field left out is taken from the states beneath. */
  hearing?(): Partial<Hearing>;
  /** What this state is, for the playthrough trace: a screen or sheet, or a minigame and its case. */
  trace?(): Spot;
  /** What a reload needs to open this state again as it is drawn now; null or left out when it is not reopened. A state
   * calls `StateStack.kept` whenever this changes. */
  keep?(): Screen | null;
}

interface Entry {
  state: PageState;
  layer: HTMLElement;
  /** The scroll offsets of the layer's scrolling elements, kept while a covering state has the layer out of the page. */
  scrolled: Map<HTMLElement, number>;
  /** What had the focus when the layer was laid. */
  from: Element | null;
}

export class StateStack {
  private readonly entries: Entry[] = [];
  private listener: ((hearing: Hearing) => void) | null = null;
  private keeper: ((screens: Screen[]) => void) | null = null;

  constructor(private readonly root: HTMLElement) {}

  get depth(): number {
    return this.entries.length;
  }

  /** The state the player is on: a state clearing itself away is already gone to them. */
  top(): PageState | undefined {
    return this.entries.filter((e) => e.state.clearing !== true).at(-1)?.state;
  }

  push(state: PageState): void {
    const layer = this.root.ownerDocument.createElement('section');
    layer.className = 'layer';
    const from = this.root.ownerDocument.activeElement;
    this.root.append(layer);
    this.entries.push({ state, layer, scrolled: new Map(), from });
    state.enter(layer);
    const spot = state.trace?.();
    if (spot !== undefined) traceOpened(spot);
    this.showTopmost();
    this.retune();
    this.kept();
  }

  pop(): PageState | undefined {
    const entry = this.entries.pop();
    if (entry === undefined) return undefined;
    this.closed(entry);
    return entry.state;
  }

  /** Takes `state` off the stack wherever it lies, and does nothing once it has left: how a state closes itself after a
   * wait, when another may lie over it or the scene have changed. */
  remove(state: PageState): void {
    const at = this.entries.findIndex((e) => e.state === state);
    if (at === -1) return;
    const [entry] = this.entries.splice(at, 1);
    this.closed(entry!);
  }

  private closed(entry: Entry): void {
    entry.state.exit();
    entry.layer.remove();
    const spot = entry.state.trace?.();
    if (spot !== undefined) traceClosed(spot);
    this.showTopmost();
    const doc = this.root.ownerDocument;
    if (doc.activeElement === doc.body) returnFocus(entry.from, this.entries.filter((e) => e.state.clearing !== true).at(-1)?.layer);
    this.retune();
    this.kept();
  }

  /** Pops every state, then pushes `state`: a change of scene rather than an overlay. */
  replace(state: PageState): void {
    while (this.entries.length > 0) this.pop();
    this.push(state);
  }

  /** Puts the layers in and out of reach again: a state began clearing itself away. */
  reach(): void {
    const top = this.entries.map((e) => e.state.clearing === true).lastIndexOf(false);
    this.entries.forEach((e, i) => { e.layer.inert = e.state.clearing === true || i < top; });
  }

  /** Every state's trace spot, bottom first: where the player is, for the leave report. */
  spots(): Spot[] {
    return this.entries.flatMap((e) => (e.state.trace === undefined ? [] : [e.state.trace()]));
  }

  /** What each open state keeps of itself, bottom first, leaving out those that keep nothing. */
  screens(): Screen[] {
    return this.entries.flatMap((e) => e.state.keep?.() ?? []);
  }

  /** The one listener told the open screens after every push and pop and whenever a state's kept part changes; null
   * stops it. */
  onKept(keeper: ((screens: Screen[]) => void) | null): void {
    this.keeper = keeper;
  }

  /** Tells the keeper the open screens again: a state's kept part changed without a push or pop. */
  kept(): void {
    this.keeper?.(this.screens());
  }

  /** What the page should sound like now: each field from the topmost state that gives it. */
  hearing(): Hearing {
    let place: Place | null | undefined;
    let weather: string | null | undefined;
    for (let i = this.entries.length - 1; i >= 0 && (place === undefined || weather === undefined); i--) {
      const heard = this.entries[i]!.state.hearing?.() ?? {};
      if (place === undefined && heard.place !== undefined) place = heard.place;
      if (weather === undefined && heard.weather !== undefined) weather = heard.weather;
    }
    return { place: place ?? null, weather: weather ?? null };
  }

  /** The one listener told every hearing from now on, starting with the current one. */
  onHearing(listener: (hearing: Hearing) => void): void {
    this.listener = listener;
    listener(this.hearing());
  }

  /** Tells the listener again: a state's hearing changed without a push or pop (the counter moved to another day). */
  retune(): void {
    this.listener?.(this.hearing());
  }

  /** A layer under a covering state is taken out of the page whole, and put back in its place when it shows again, so no
   * control is in the page twice with one copy out of sight (#995), keeping the scroll of what scrolls inside it. */
  private showTopmost(): void {
    this.reach();
    let covered = false;
    let above: HTMLElement | null = null;
    for (let i = this.entries.length - 1; i >= 0; i--) {
      const entry = this.entries[i]!;
      if (covered) {
        if (entry.layer.isConnected) this.takeOut(entry);
      } else {
        if (!entry.layer.isConnected) {
          this.root.insertBefore(entry.layer, above);
          this.scrollBack(entry);
        }
        above = entry.layer;
      }
      covered ||= entry.state.covers;
    }
  }

  private takeOut(entry: Entry): void {
    for (const el of [entry.layer, ...entry.layer.querySelectorAll<HTMLElement>('*')]) {
      if (el.scrollTop > 0) entry.scrolled.set(el, el.scrollTop);
    }
    entry.layer.remove();
  }

  /** A state sizes its room to its layer, which measured nothing while out of the page: the scroll goes back once the layer
   * has its size again, when the room is as tall as it was. */
  private scrollBack(entry: Entry): void {
    if (entry.scrolled.size === 0) return;
    const sizes = new ResizeObserver(() => {
      sizes.disconnect();
      for (const [el, top] of entry.scrolled) el.scrollTop = top;
      entry.scrolled.clear();
    });
    sizes.observe(entry.layer);
  }
}
