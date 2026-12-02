// The counter as the first page state: draws the room from the API, scaled by whole numbers to its layer.
import './counter.css';
import './talk/talk.css';
import './time/time.css';
import './make/make.css';
import { postCommand, type Outcome, type PageView, type StateView } from '../api';
import { BackRoomState, type Links } from '../backroom/state';
import type { Hearing, PageState, StateStack } from '../shell/stack';
import { CalendarSheet } from './sheet';
import { WindowSheet } from './window-sheet';
import { ShelvesSheet } from './shelves/sheet';
import { GrimoireSheet } from '../grimoire/sheet';
import { MakeSheet } from './make/sheet';
import { SourceSheet } from './source/sheet';
import { endSlot } from './time/end';
import { WaitOfferSheet } from './time/offer';
import { makeGuide } from './make/guide';
import { PassedSheet } from './time/passed';
import { drawCounter } from './scene';
import { el, refuse } from './dom';
import { loadCounter, openShop, type Loaded } from './load';
import { applyScale, scaleFor } from './scale';
import { counterFrom, needsName, type Counter } from './facts';
import { OpeningState } from './opening/opening';
import { DOWN_LINE, play, settle, type Step } from './talk/play';
import { openCase } from '../diagnosis/open';
import { atEnd, keptIndex, talkFor, type Item, type Talk } from './talk/talk';
import { fitBackdrop } from './backdrop';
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
  private replies: Item[] = [];
  private index = 0;
  private message: string | null = null;
  /** A command is on its way: a second tap meanwhile is ignored, so one tap is one command. */
  private sending = false;
  /** How many account-book pages the player has closed for the beat at the counter. */
  private closed: { beat: string; count: number } | null = null;

  /** `home` makes the title, for the edge shelf's way back to it. */
  constructor(private readonly stack: StateStack, private readonly home: () => PageState) {}

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('counter-layer');
    this.observer = new ResizeObserver(() => this.fit());
    this.observer.observe(layer);
    this.fit();
    void loadCounter().then((loaded) => this.draw(loaded));
  }

  exit(): void {
    this.observer?.disconnect();
  }

  private fit(): void {
    const layer = this.layer;
    if (layer === undefined) return;
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
  }

  /** The counter as drawn: a save still waiting for its player's name shows an empty room, no visitor yet. */
  private shown(): Counter | null {
    return this.counter !== null && needsName(this.counter) ? null : this.counter;
  }

  private reading(): Reading {
    return { talk: this.talk(), index: this.index, message: this.message, page: this.page() };
  }

  private talk(): Talk {
    const shown = this.shown();
    return talkFor(shown?.visit ?? null, this.replies, shown?.closing ?? null);
  }

  /** The account-book page open beside the visitor: after any reply to the last command is read, until it is closed. */
  private page(): PageView | null {
    const visit = this.shown()?.visit ?? null;
    if (visit === null || this.index < this.replies.length) return null;
    const read = this.closed?.beat === visit.beat ? this.closed.count : 0;
    return visit.pages[read] ?? null;
  }

  private closePage(): void {
    const visit = this.shown()?.visit ?? null;
    if (visit === null) return;
    this.closed = { beat: visit.beat, count: (this.closed?.beat === visit.beat ? this.closed.count : 0) + 1 };
    this.redrawVisitor();
  }

  private hands() {
    return {
      openCalendar: () => this.stack.push(new CalendarSheet(this.stack, this.counter, (k, p, c) => this.send(k, p, c))),
      openWindow: () => { if (this.counter !== null) this.stack.push(new WindowSheet(this.stack, this.counter)); },
      openShelves: () => { if (this.counter !== null) this.stack.push(new ShelvesSheet(this.stack, this.counter, (shelf) => this.findClue(shelf))); },
      openGrimoire: () => { if (this.counter !== null) this.stack.push(new GrimoireSheet(this.stack, this.counter.saveId)); },
      openMortar: () => {
        if (this.counter !== null) this.stack.push(new MakeSheet(this.stack, this.counter, (k, p, c) => this.send(k, p, c), this.guide()));
      },
      openSupplies: () => {
        if (this.counter !== null) this.stack.push(new SourceSheet(this.stack, this.counter, (k, p, c) => this.send(k, p, c)));
      },
      openWait: () => { if (this.counter !== null) this.stack.push(new WaitOfferSheet(this.stack, this.counter, (k, p, c) => this.send(k, p, c))); },
      toTitle: () => this.stack.replace(this.home()),
      endSlot: (control: HTMLElement) => this.endSlot(control),
      openBackRoom: () => { if (this.counter !== null) this.stack.push(new BackRoomState(this.stack, this.counter.saveId, this.links())); },
      advance: () => this.advance(),
      closePage: () => this.closePage(),
      openCase: (control: HTMLElement) => this.openCase(control),
      send: (kind: string, payload: Payload, control: HTMLElement) => this.send(kind, payload, control),
      introduce: (intro: string, line: string | null, then: () => void) => this.introduce(intro, line, then),
      clearTalk: () => { this.replies = []; this.index = 0; if (this.layer !== undefined) this.show(this.layer.ownerDocument, this.layer); },
    };
  }

  /** An introduction's step done (`intro/intro.ts`): the room redraws, says `line` if given, and `then` runs either way. */
  private introduce(intro: string, line: string | null, then: () => void): void {
    const { counter, layer } = this;
    if (counter === null || layer === undefined || this.sending) return;
    this.sending = true;
    void postCommand(counter.saveId, counter.commands, 'introduce', { intro }).then((outcome) => {
      this.sending = false;
      if (outcome.kind === 'played') {
        [this.counter, this.message] = [counterFrom(outcome.result.state), line];
        this.show(layer.ownerDocument, layer);
      }
      then();
    });
  }

  private endSlot(control: HTMLElement): void {
    if (this.counter !== null && !this.sending) void endSlot(this.stack, this.counter, (k, p, c) => this.send(k, p, c), control);
  }

  /** A shelf's clue was shown: tell the server, which writes the grimoire entry. The room is not redrawn, so the shelves
   * stay open; the counter only takes the newer state, so its next command is not stale. */
  private findClue(shelf: string): void {
    const { counter } = this;
    if (counter === null || this.sending) return;
    this.sending = true;
    void postCommand(counter.saveId, counter.commands, 'find_clue', { shelf }).then((outcome) => {
      this.sending = false;
      if (outcome.kind === 'played') this.counter = counterFrom(outcome.result.state);
    });
  }

  /** How the back room, laid over the counter, keeps it on the newest state and hands back to it. */
  private links(): Links {
    return {
      sync: (state: StateView) => { this.counter = counterFrom(state); },
      send: (kind, payload, control) => this.send(kind, payload, control),
      back: () => {
        const layer = this.layer;
        if (layer === undefined) return;
        this.replies = [];
        this.index = 0;
        this.message = null;
        this.show(layer.ownerDocument, layer);
        if (this.room !== undefined) refocus(this.room);
      },
    };
  }

  private draw(loaded: Loaded): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const doc = layer.ownerDocument;
    this.counter = loaded.kind === 'counter' ? loaded.counter : null;
    this.replies = [];
    this.index = 0;
    this.message = null;
    this.show(doc, layer);
    const room = this.room;
    if (loaded.kind === 'closed') room?.querySelector('.surface')?.append(notice(doc, DOWN_LINE));
    if (loaded.kind === 'no-save') room?.querySelector('.surface')?.append(this.openButton(doc));
    if (loaded.kind === 'counter' && needsName(loaded.counter)) {
      this.stack.push(new OpeningState(this.stack, loaded.counter, (counter) => this.named(counter)));
    }
  }

  /** The opening signed the ledger: the counter takes the named state underneath it, to show once the opening closes. */
  private named(counter: Counter): void {
    const layer = this.layer;
    this.counter = counter;
    this.replies = [];
    this.index = 0;
    this.message = null;
    if (layer !== undefined) this.show(layer.ownerDocument, layer);
  }

  /** Draws the whole room from the current counter and reading. */
  private show(doc: Document, layer: HTMLElement): void {
    this.room = drawCounter(doc, this.shown(), this.reading(), this.hands());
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

  /** Lays the diagnosis work surface over the counter; what the commit came to is settled here when it comes back. */
  private openCase(control: HTMLElement): void {
    const { counter } = this;
    const visit = counter?.visit ?? null;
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
    void openCase(this.stack, counter.saveId, counter.commands, visit, back).then((opened) => {
      this.sending = false;
      if (!opened) refuse(control);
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
    this.index = Math.min(this.index + 1, this.talk().items.length - 1);
    const layer = this.layer;
    if ((this.guide() === null && this.counter?.introductions.step == null) || layer === undefined) {
      this.redrawVisitor();
      return;
    }
    this.show(layer.ownerDocument, layer);
    if (this.room !== undefined) refocus(this.room);
  }

  /** After a command: a moved counter is redrawn whole from the state that came back; a held one only gets its line. */
  private apply(step: Step, control: HTMLElement): void {
    this.sending = false;
    const layer = this.layer;
    if (layer === undefined) return;
    if (step.kind === 'moved') {
      while (this.stack.depth > 1) this.stack.pop();
      this.message = null;
      this.index = keptIndex(this.counter, step.counter, step.replies, this.index, this.replies.length);
      this.counter = step.counter;
      this.replies = step.replies;
      const focused = layer.contains(layer.ownerDocument.activeElement);
      this.show(layer.ownerDocument, layer);
      if (focused && this.room !== undefined) refocus(this.room);
      if (step.passed.length > 0) this.stack.push(new PassedSheet(this.stack, step.passed, step.passing));
    } else if (step.message === null) {
      refuse(control);
    } else {
      this.message = step.message;
      this.redrawVisitor();
    }
  }

  private openButton(doc: Document): HTMLElement {
    const button = el(doc, 'button', 'open-shop', 'Open the shop');
    button.type = 'button';
    button.addEventListener('click', () => {
      button.disabled = true;
      void openShop().then((loaded) => this.draw(loaded));
    });
    return button;
  }
}

function notice(doc: Document, words: string): HTMLElement {
  return el(doc, 'p', 'notice', words);
}
