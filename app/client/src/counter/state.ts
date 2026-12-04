// The counter as the first page state: draws the room from the API, scaled by whole numbers to its layer.
import './counter.css';
import './talk/talk.css';
import './time/time.css';
import './make/make.css';
import { getPlace, postCommand, type Outcome, type PlaceView, type StateView } from '../api';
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
import { DOWN_LINE, REFUSED_LINE, play, settle, type Step } from './talk/play';
import { openCase } from '../diagnosis/open';
import { atEnd, talkFor, type Talk } from './talk/talk';
import { keepPlace, passingOf, placeAt, repliesOf, startPlace } from './talk/place';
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

  /** The days-passed pages over the counter, while the place says they are open; closing them is kept. */
  private openPages(): void {
    if (!this.place.pages || this.place.passed.length === 0) return;
    this.stack.push(new PassedSheet(this.stack, this.place.passed, passingOf(this.place), () => this.moveTo({ ...this.place, pages: false })));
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
      openCase: (control: HTMLElement) => this.openCase(control),
      send: (kind: string, payload: Payload, control: HTMLElement) => this.send(kind, payload, control),
      introduce: (intro: string, _line: string | null, then: () => void) => this.introduce(intro, then),
      clearTalk: () => { this.moveTo({ ...this.place, index: repliesOf(this.place).length }); if (this.layer !== undefined) this.show(this.layer.ownerDocument, this.layer); },
    };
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
    this.show(doc, layer);
    const room = this.room;
    if (loaded.kind === 'closed') room?.querySelector('.surface')?.append(notice(doc, DOWN_LINE));
    if (loaded.kind === 'refused') room?.querySelector('.surface')?.append(notice(doc, REFUSED_LINE));
    if (loaded.kind === 'no-save') room?.querySelector('.surface')?.append(this.openButton(doc));
    if (loaded.kind === 'counter' && needsName(loaded.counter)) {
      this.stack.push(new OpeningState(this.stack, loaded.counter, (counter) => this.named(counter)));
    } else this.openPages();
  }

  /** The opening signed the ledger: the counter takes the named state underneath it, to show once the opening closes. */
  private named(counter: Counter): void {
    const layer = this.layer;
    this.counter = counter;
    this.place = startPlace(counter.commands);
    this.message = null;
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
    this.moveTo({ ...this.place, index: Math.min(this.place.index + 1, this.talk().items.length - 1) });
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
      this.counter = step.counter;
      this.place = step.place;
      const focused = layer.contains(layer.ownerDocument.activeElement);
      this.show(layer.ownerDocument, layer);
      if (focused && this.room !== undefined) refocus(this.room);
      this.openPages();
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
