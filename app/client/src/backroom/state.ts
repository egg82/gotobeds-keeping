// The back room as a page state pushed over the counter at night: it takes the screen alone, drawn from the API's
// state, and sends the night's workings of its own (`renew` from the wall, `thread` from the threading surface laid over
// it, `unthread`, `call_back` and `burn` from theirs). Anything that ends the
// night (ending the slot, a wait from the calendar) goes through the counter, which settles it and closes this room.
import './backroom.css';
import '../counter/counter.css';
import '../counter/talk/talk.css';
import { getJars, getState, postCommand, type LineView, type Outcome, type StateView } from '../api';
import { el, refuse } from '../counter/dom';
import { counterFrom } from '../counter/facts';
import { applyScale, scaleFor } from '../counter/scale';
import { CalendarSheet } from '../counter/sheet';
import { WindowSheet } from '../counter/window-sheet';
import { GrimoireSheet } from '../grimoire/sheet';
import { JarSheet } from '../jars/sheet';
import type { Send } from '../counter/talk/choices';
import { DOWN_LINE, FULL_DAY_LINE } from '../counter/talk/play';
import { endSlot } from '../counter/time/end';
import type { Hearing, PageState, StateStack } from '../shell/stack';
import { openThreading } from '../threading/open';
import { openUnthreading } from '../unthreading/open';
import { openBottle } from '../bottle/open';
import { openForgetting } from '../forgetting/open';
import { backRoomFrom, type CallFacts, type ForgetFacts, type ReleaseFacts, type WorkFacts } from './facts';
import { drawBackRoom, type RoomActions } from './scene';

export interface Links {
  /** Keeps the counter beneath on the newest state, so the next command it sends follows on from this room's. */
  sync(state: StateView): void;
  /** Sends a command through the counter, which settles it, redraws, and closes this room. */
  send: Send;
  /** Back to the counter, which redraws from the state last synced. */
  back(): void;
}

/** A line the shop says on the room's table, from the page rather than the server. */
function shopLine(id: string, text: string): LineView {
  return { id, speaker: { kind: 'shop', id: null, name: null }, mood: 'neutral', spans: [{ text, points_at: [], cue: null }], figures: [] };
}

export class BackRoomState implements PageState {
  trace() { return { screen: 'back_room' }; }
  readonly covers = true;
  hearing(): Partial<Hearing> {
    return { place: 'back' };
  }
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private view: StateView | null = null;
  /** What the last threading said, read on the table until the room is redrawn from another command. */
  private lines: LineView[] = [];
  private sending = false;
  /** A jar lit since the shelf was last opened (the account's shelf, read when the room loads and after its commands). */
  private glint = false;

  constructor(private readonly stack: StateStack, private readonly saveId: number, private readonly links: Links) {}

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('counter-layer');
    this.observer = new ResizeObserver(() => applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight)));
    this.observer.observe(layer);
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    this.onKey = (e) => { if (e.key === 'Escape' && this.stack.top() === this) this.toCounter(); };
    layer.ownerDocument.addEventListener('keydown', this.onKey);
    void this.load();
  }

  exit(): void {
    this.observer?.disconnect();
    if (this.onKey !== undefined) this.layer?.ownerDocument.removeEventListener('keydown', this.onKey);
  }

  private async load(): Promise<void> {
    const [state] = await Promise.all([getState(this.saveId), this.readGlint()]);
    if (state.ok) {
      this.view = state.value;
      this.links.sync(state.value);
    }
    this.draw();
  }

  private async readGlint(): Promise<void> {
    const jars = await getJars();
    this.glint = jars.ok && jars.value.some((j) => j.unseen);
  }

  private actions(view: StateView): RoomActions {
    const counter = counterFrom(view);
    return {
      openWork: (work, control) => this.openWork(view, work, control),
      renew: (renew, control) => void this.send(view, control, 'renew', { ring: renew.ring }),
      unthreadNow: (work, control) => void this.send(view, control, 'unthread', { visit: work.visit, charms: [] }),
      stayUp: (control) => void this.send(view, control, 'stay_up', {}),
      openCalendar: () => this.stack.push(new CalendarSheet(this.stack, counter, this.links.send)),
      openWindow: () => this.stack.push(new WindowSheet(this.stack, counter)),
      openGrimoire: () => this.stack.push(new GrimoireSheet(this.stack, counter.saveId)),
      openJars: () => this.stack.push(new JarSheet(this.stack, () => { this.glint = false; this.draw(); })),
      endSlot: (control: HTMLElement) => { void endSlot(this.stack, counter, this.links.send, control); },
      toCounter: () => this.toCounter(),
      introduce: (intro, line, then) => void this.introduce(view, intro, line, then),
    };
  }

  /** An introduction's step done (`intro/intro.ts`): the room redraws from the answer, then `then` runs either way. A
   * greyed control's line is read on the table, as a working's is. */
  private async introduce(view: StateView, intro: string, line: string | null, then: () => void): Promise<void> {
    if (this.sending) return;
    this.sending = true;
    const outcome = await postCommand(view.save_id, view.commands, 'introduce', { intro });
    this.sending = false;
    if (outcome.kind === 'played') {
      this.view = outcome.result.state;
      this.lines = line === null ? [] : [shopLine(intro, line)];
      this.links.sync(outcome.result.state);
      this.draw();
    }
    then();
  }

  private draw(): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const doc = layer.ownerDocument;
    const view = this.view;
    if (view === null) {
      layer.replaceChildren(el(doc, 'div', 'counter back', el(doc, 'p', 'notice', DOWN_LINE)));
      return;
    }
    const focused = layer.querySelector<HTMLElement>(':focus')?.dataset['visit'];
    layer.replaceChildren(drawBackRoom(doc, counterFrom(view), backRoomFrom(view), this.lines, this.actions(view), this.glint));
    const again = focused === undefined ? null : layer.querySelector<HTMLElement>(`[data-visit="${focused}"]`);
    (again ?? layer.querySelector<HTMLElement>('.work-slip:not([aria-disabled])') ?? layer.querySelector<HTMLElement>('.door-back'))?.focus();
  }

  private openWork(view: StateView, work: WorkFacts | ReleaseFacts | CallFacts | ForgetFacts, control: HTMLElement): void {
    if (this.sending) return;
    this.sending = true;
    const at = { saveId: view.save_id, commands: view.commands };
    const settle = (outcome: Outcome | null): void => this.settle(outcome);
    const opening = !('kind' in work) ? openThreading(this.stack, { ...at, job: work }, settle)
      : work.kind === 'release' ? openUnthreading(this.stack, { ...at, job: work }, settle)
        : work.kind === 'call' ? openBottle(this.stack, { ...at, job: work }, settle)
          : openForgetting(this.stack, { ...at, job: work }, settle);
    void opening
      .then((opened) => {
        this.sending = false;
        if (!opened) refuse(control);
      });
  }

  /** Staying up, renewing a ring and a releasing with one winning charm set are one tap each: the command is sent here,
   * and the room redraws from the state it returns. */
  private async send(view: StateView, control: HTMLElement, kind: 'stay_up' | 'renew' | 'unthread',
    payload: Record<string, string | readonly string[]>): Promise<void> {
    if (this.sending) return;
    this.sending = true;
    const outcome = await postCommand(view.save_id, view.commands, kind, payload);
    this.sending = false;
    if (outcome.kind === 'refused' || outcome.kind === 'down') refuse(control);
    else this.settle(outcome);
  }

  /** What the threading came to: a tied ring redraws the room from the state it returned; a stale log reloads. */
  private settle(outcome: Outcome | null): void {
    if (outcome?.kind === 'played') {
      this.view = outcome.result.state;
      this.lines = outcome.result.said;
      this.links.sync(outcome.result.state);
      this.draw();
      void this.readGlint().then(() => this.draw());
    } else if (outcome?.kind === 'stale') {
      void this.load();
    } else if (outcome?.kind === 'limited') {
      this.lines = [shopLine('limited', FULL_DAY_LINE)];
      this.draw();
    } else {
      this.draw();
    }
  }

  private toCounter(): void {
    this.stack.pop();
    this.links.back();
  }
}
