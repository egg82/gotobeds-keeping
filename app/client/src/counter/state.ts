// The counter as the first page state: draws the room from the API, scaled by whole numbers to its layer. It keeps the
// save's place: the reading, and the screens open over it, so a reload draws and opens the same again.
import './counter.css';
import './talk/talk.css';
import './time/time.css';
import './make/make.css';
import { getPlace, onPlayed, postCommand, type CounterView, type Outcome, type PlaceView, type Screen, type StateView, type WalkView } from '../api';
import type { Links } from '../backroom/state';
import type { Hearing, PageState, StateStack } from '../shell/stack';
import { screenOf } from './reopen';
import { endSlot } from './time/end';
import { LetItGoSheet, type LetGoAsk } from './time/let-it-go';
import { makeGuide } from './make/guide';
import { nightfall } from './time/nightfall';
import { drawCounter } from './scene';
import { refuse } from './dom';
import { noticeOf } from './notices';
import { loadCounter, type Loaded } from './load';
import { trackMore } from './more';
import { applyScale, scaleFor } from './scale';
import { counterFrom, needsName, type Counter } from './facts';
import { OpeningState } from './opening/opening';
import { play, settle, type Step } from './talk/play';
import { openSurface, type Pencilled } from './talk/surface';
import { atEnd, talkFor, type Talk } from './talk/talk';
import { keepPlace, placeAt, repliesOf, startPlace } from './talk/place';
import { fitBackdrop, takeOver } from './backdrop';
import { drawParts, refocus, refresh, type Reading } from './talk/visitor';
import type { Payload } from './talk/choices';

export class CounterState implements PageState {
  trace() { return { screen: 'counter' }; }
  readonly covers = true;
  hearing(): Partial<Hearing> {
    return { place: 'shop', weather: this.counter?.day.weather ?? null };
  }
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private counter: Counter | null = null;
  private room: HTMLElement | undefined;
  /** Where the player is reading, as the server keeps it: what the last command said, the slip's line, the pages. */
  private place: PlaceView = startPlace(0);
  /** A held command's line (the shop down, the day's commands spent): about the connection, so never kept. */
  private message: string | null = null;
  /** A command is on its way: a second tap meanwhile is ignored, so one tap is one command. */
  private sending = false;
  /** The opening's lines, reopened by a reload after signing, are still being read: the room stays empty beneath. */
  private holding = false;

  /** `home` makes the title, for the edge shelf's way back to it. */
  constructor(private readonly stack: StateStack, private readonly home: () => PageState) {}

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('counter-layer');
    trackMore(layer);
    this.observer = new ResizeObserver(() => this.fit());
    this.observer.observe(layer);
    this.fit();
    onPlayed((result) => this.moveTo({ ...result.place, screens: this.stack.screens() }));
    this.stack.onKept((screens) => { if (this.counter !== null) this.moveTo({ ...this.place, screens }); });
    void loadCounter().then((loaded) => this.draw(loaded));
  }

  exit(): void {
    this.observer?.disconnect();
    onPlayed(null);
    this.stack.onKept(null);
  }

  private fit(): void {
    if (this.layer !== undefined) applyScale(this.layer, scaleFor(this.layer.clientWidth, this.layer.clientHeight));
  }

  /** The counter as drawn: a save still waiting for its player's name shows an empty room, no visitor yet. */
  private shown(): Counter | null {
    return this.counter !== null && (needsName(this.counter) || this.holding) ? null : this.counter;
  }

  private reading(): Reading {
    return { talk: this.talk(), index: this.place.index, message: this.message ?? this.place.note };
  }

  private talk(): Talk {
    const shown = this.shown();
    return talkFor(shown?.visit ?? null, repliesOf(this.place), shown?.closing ?? null);
  }

  /** Moves the reading and tells the server, so a return to the save comes back to it. */
  private moveTo(place: PlaceView): void {
    this.place = place;
    if (this.counter !== null) keepPlace(this.counter.saveId, place);
  }

  /** Days passed open no pages: a place the server still keeps as open is closed once its line is on the slip. */
  private closePages(): void { if (this.place.pages) this.moveTo({ ...this.place, pages: false }); }

  private hands() {
    return {
      openCalendar: () => this.open({ screen: 'calendar', wait: null }),
      openWindow: () => this.open({ screen: 'window' }),
      openShelves: () => this.open({ screen: 'shelves', orders: {} }),
      openGrimoire: () => this.open({ screen: 'grimoire', section: 0, page: 0 }),
      openMortar: () => this.open({ screen: 'make', aside: {} }),
      openSupplies: () => this.open({ screen: 'source' }),
      openWait: () => this.open({ screen: 'wait' }),
      toTitle: () => this.stack.replace(this.home()),
      endSlot: (control: HTMLElement) => { if (this.counter !== null && !this.sending) void endSlot(this.stack, this.counter, (k, p, c) => this.send(k, p, c), control); },
      letItGo: (ask: LetGoAsk) => { if (!this.sending) this.stack.push(new LetItGoSheet(this.stack, ask, (k, p, c) => this.send(k, p, c))); },
      openBackRoom: () => this.open({ screen: 'back_room', table: null }),
      advance: () => this.advance(),
      say: (line: string) => { this.message = line; if (this.layer !== undefined) this.show(this.layer.ownerDocument, this.layer); },
      openCase: (control: HTMLElement) => this.openCase(control),
      send: (kind: string, payload: Payload, control: HTMLElement) => this.send(kind, payload, control),
      introduce: (intro: string, _line: string | null, then: () => void) => this.introduce(intro, then),
      clearTalk: () => { this.moveTo({ ...this.place, index: repliesOf(this.place).length }); if (this.layer !== undefined) this.show(this.layer.ownerDocument, this.layer); },
      // A done slot's last line read: the slip empties and the focus goes to End, the way on; no time passes.
      closeSlip: () => { this.moveTo({ ...this.place, index: this.talk().items.length }); if (this.layer !== undefined) this.show(this.layer.ownerDocument, this.layer); this.room?.querySelector<HTMLElement>('[data-action="end_slot"]')?.focus(); },
    };
  }

  /** Lays `screen` over the counter as a place keeps it (`reopen.ts`), with `above` laid on the back room in turn. */
  private open(screen: Screen, above: Screen | null = null, walk: WalkView | null = null): void {
    const state = screenOf(screen, above, {
      stack: this.stack, counter: this.counter, place: this.place, send: (k, p, c) => this.send(k, p, c), record: (k, p) => this.record(k, p),
      guide: () => this.guide(), links: () => this.links(), named: (c) => this.named(c), openCase: (pencilled, walked) => this.openCase(null, pencilled, walked),
    }, walk);
    if (state !== null) this.stack.push(state);
  }

  /** An introduction's step done (`intro/intro.ts`): the room redraws with what the server kept (the line of a greyed
   * control tapped early is the place's `note`), and `then` runs either way. */
  private introduce(intro: string, then: () => void): void {
    const { counter, layer } = this;
    if (counter === null || layer === undefined || this.sending) return;
    this.sending = true;
    void postCommand(counter.saveId, counter.commands, 'introduce', { intro }).then((outcome) => {
      this.sending = false;
      if (outcome.kind === 'played') {
        [this.counter, this.place, this.message] = [counterFrom(outcome.result.state), outcome.result.place, null];
        this.show(layer.ownerDocument, layer);
      }
      then();
    });
  }

  /** A command the shelves' own taps cause (a clue shown, the first tidy tap): the counter takes the newer state without redrawing, so the shelves stay open. */
  private record(kind: string, payload: Payload): void {
    const { counter } = this;
    if (counter === null || this.sending) return;
    this.sending = true;
    void postCommand(counter.saveId, counter.commands, kind, payload).then((outcome) => {
      this.sending = false;
      if (outcome.kind === 'played') [this.counter, this.place] = [counterFrom(outcome.result.state), outcome.result.place];
    });
  }

  /** How the back room, laid over the counter, keeps it on the newest state and hands back to it. */
  private links(): Links {
    return {
      sync: (state: StateView) => { this.counter = counterFrom(state); },
      send: (kind, payload, control) => this.send(kind, payload, control),
      back: () => void this.reread(),
    };
  }

  /** Back from the back room, whose commands the counter did not draw: the reading as the server now keeps it. */
  private async reread(): Promise<void> {
    const { counter, layer } = this;
    if (counter === null || layer === undefined) return;
    this.place = placeAt(counter.commands, await getPlace(counter.saveId));
    this.message = null;
    this.show(layer.ownerDocument, layer);
    if (this.room !== undefined) refocus(this.room);
  }

  private draw(loaded: Loaded): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const doc = layer.ownerDocument;
    this.counter = loaded.kind === 'counter' ? loaded.counter : null;
    this.place = loaded.kind === 'counter' ? loaded.place : startPlace(0);
    this.message = null;
    const [first, above] = this.place.screens;
    this.place = { ...this.place, screens: [] }; // until each screen opened again says it is open
    this.holding = first?.screen === 'opening' && this.counter?.opening != null;
    this.show(doc, layer);
    const notice = noticeOf(doc, loaded, (opened) => this.draw(opened));
    if (notice !== null) this.room?.querySelector('.surface')?.append(notice);
    if (loaded.kind === 'counter' && needsName(loaded.counter)) {
      this.stack.push(new OpeningState(this.stack, loaded.counter, (counter) => this.named(counter)));
    } else {
      this.closePages();
      if (first !== undefined && this.stack.depth === 1) this.open(first, above ?? null, loaded.kind === 'counter' ? loaded.walk : null);
    }
  }

  /** The opening signed the ledger: the counter takes the named state underneath it, to show once the opening closes. */
  private named(counter: Counter): void {
    const layer = this.layer;
    this.counter = counter;
    this.place = startPlace(counter.commands);
    this.message = null;
    this.holding = false;
    if (layer !== undefined) this.show(layer.ownerDocument, layer);
  }

  /** Draws the whole room from the current counter and reading. */
  private show(doc: Document, layer: HTMLElement): void {
    const shown = this.room?.querySelector<HTMLElement>('.scene-pane');
    this.room = drawCounter(doc, this.shown(), this.reading(), this.hands());
    takeOver(this.room.querySelector<HTMLElement>('.scene-pane'), shown);
    layer.replaceChildren(this.room);
    fitBackdrop(this.room.querySelector<HTMLElement>('.scene-pane:not(.none)'));
    this.stack.retune(); // the day, and with it the weather outside, may have moved
  }

  /** Swaps only the visitor's parts: the room around them is left running. */
  private redrawVisitor(): void {
    const room = this.room;
    if (room === undefined) return;
    refresh(room, drawParts(room.ownerDocument, this.shown(), this.reading(), this.hands()));
  }

  private send(kind: string, payload: Payload, control: HTMLElement): void {
    if (this.counter === null || this.sending) return;
    this.sending = true;
    void play(this.counter, kind, payload).then((step) => this.apply(step, control));
  }

  /** Lays the visitor's work surface over the counter (a diagnosis, or an everyday bottle), with what a reload found
   * `pencilled` on it (and the visit of a walk-through it found open, `walked`); what the commit came to is settled here
   * when it comes back. */
  private openCase(control: HTMLElement | null, pencilled?: Pencilled, walked?: CounterView): void {
    const { counter } = this;
    const visit = walked ?? counter?.visit ?? null;
    if (counter === null || visit === null || this.sending) return;
    this.sending = true;
    const back = (outcome: Outcome | null) => {
      if (outcome === null) {
        if (this.room !== undefined) refocus(this.room);
        return;
      }
      this.sending = true;
      void settle(counter, outcome).then((step) => {
        this.apply(step, control);
        if (this.room !== undefined) refocus(this.room);
      });
    };
    void openSurface(this.stack, counter, visit, back, pencilled, walked !== undefined).then((opened) => {
      this.sending = false;
      if (!opened && control !== null) refuse(control);
    });
  }

  /** Making's guided First, when it runs now (`make/guide.ts`). */
  private guide() {
    const reading = this.reading();
    return makeGuide(this.shown(), atEnd(reading.talk, reading.index));
  }

  /** The next line. Reaching the last one may start a guided First or show an introduction's step, which light the room,
   * so those redraw it whole. */
  private advance(): void {
    this.moveTo({ ...this.place, index: Math.min(this.place.index + 1, this.talk().items.length - 1) });
    const layer = this.layer;
    if ((this.guide() === null && this.counter?.introductions.step == null) || layer === undefined) {
      this.redrawVisitor();
      return;
    }
    this.show(layer.ownerDocument, layer);
    if (this.room !== undefined) refocus(this.room);
  }

  /** A moved counter drawn whole from the state that came back, over the screens it closes. */
  private land(layer: HTMLElement, counter: Counter, place: PlaceView): void {
    while (this.stack.depth > 1) this.stack.pop();
    this.message = null;
    [this.counter, this.place] = [counter, place];
    const focused = layer.contains(layer.ownerDocument.activeElement);
    this.show(layer.ownerDocument, layer);
    if (focused && this.room !== undefined) refocus(this.room);
    this.closePages();
  }

  /** After a command: a moved counter is redrawn whole from the state that came back; a held one only gets its line. */
  private apply(step: Step, control: HTMLElement | null): void {
    this.sending = false;
    const layer = this.layer;
    if (layer === undefined) return;
    if (step.kind === 'moved') {
      nightfall(layer, this.shown(), step.counter, () => this.land(layer, step.counter, step.place));
    } else if (step.message === null) {
      if (control !== null) refuse(control);
    } else {
      this.message = step.message;
      this.redrawVisitor();
    }
  }
}
