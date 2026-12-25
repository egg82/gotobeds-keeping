// The back room as a page state pushed over the counter at night: it takes the screen alone, drawn from the API's
// state, and sends the night's workings of its own (`renew` and a one-tap `unthread` from a ring's screen, `thread` from
// the threading surface laid over it, `unthread`, `call_back` and `burn` from theirs). Anything that ends the
// night (ending the slot, a wait from the calendar) goes through the counter, which settles it and closes this room.
// It keeps what its table reads, and a reload opens it again with the sheet or working that lay over it (`reopen.ts`).
import './backroom.css';
import { fitPegs, watchPegs } from './pegs';
import '../counter/counter.css';
import '../counter/talk/talk.css';
import { getJars, getRingCord, getState, getUnthreading, postCommand, type Answer, type LineView, type Outcome, type PlaceView, type Screen, type StateView, type UnthreadingView, type WalkView } from '../api';
import { el, refuse } from '../counter/dom';
import { saidOver } from '../counter/failed';
import { actionButton } from '../actions/vocabulary';
import { counterFrom } from '../counter/facts';
import { applyScale, scaleFor } from '../counter/scale';
import { CalendarSheet } from '../counter/sheet';
import { WindowSheet } from '../counter/window/window-sheet';
import { GrimoireSheet } from '../grimoire/sheet';
import { JarSheet } from '../jars/sheet';
import type { Send } from '../counter/talk/choices';
import { DOWN_LINE, FAILED_LINE, FULL_DAY_LINE } from '../counter/talk/play';
import { EndSheet, endAsker } from '../counter/time/end';
import { LetItGoSheet } from '../counter/time/let-it-go';
import type { Hearing, PageState, StateStack } from '../shell/stack';
import { openThreading } from '../threading/open';
import { openUnthreading } from '../unthreading/open';
import { openBottle } from '../bottle/open';
import { openForgetting } from '../forgetting/open';
import { backRoomFrom, type CallFacts, type ForgetFacts, type ReleaseFacts, type RenewFacts, type WorkFacts } from './facts';
import { drawBackRoom, type RoomActions } from './scene';
import { releaseScreen, renewScreen, RingSheet, type RingScreen } from './ring-sheet';
import { reopenOver, shopLine, tableOf, type Table } from './reopen';
import { WorkingState, type Plans } from './working';

export interface Links {
  /** Keeps the counter beneath on the newest state, so the next command it sends follows on from this room's. */
  sync(state: StateView): void;
  /** Sends a command through the counter, which settles it, redraws, and closes this room. */
  send: Send;
  /** Back to the counter, which redraws from the state last synced. */
  back(): void;
  /** Hands over what a command came to when the player had already walked out. */
  late(outcome: Outcome): void;
}

export class BackRoomState implements PageState {
  trace() { return { screen: 'back_room' }; }
  readonly covers = true;
  hearing(): Partial<Hearing> {
    return { place: 'back' };
  }
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private unwatch: (() => void) | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private view: StateView | null = null;
  /** What the last threading said, read on the table until the room is redrawn from another command. */
  private lines: LineView[] = [];
  private sending = false;
  /** The player walked out: a command still on its way is answered at the counter. */
  private gone = false;
  /** A jar lit since the shelf was last opened (the account's shelf, read when the room loads and after its commands). */
  private glint = false;
  /** What `lines` are, for the place: what the place's command said, its note, or nothing the place holds. */
  private table: Table = null;

  /** `found`: the place a reload found the room open in, and the screen it had over it, if any. */
  constructor(private readonly stack: StateStack, private readonly saveId: number, private readonly links: Links,
    private found: { place: PlaceView; table: Table; over: Screen | null; walk: WalkView | null } | null = null) {}

  keep(): Screen {
    const top = this.stack.top();
    return { screen: 'back_room', table: top instanceof WorkingState && top.walking ? 'said' : this.table };
  }

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('counter-layer');
    this.observer = new ResizeObserver(() => applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight)));
    this.observer.observe(layer);
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    this.unwatch = watchPegs(layer);
    this.onKey = (e) => { if (e.key === 'Escape' && this.stack.top() === this) this.toCounter(); };
    layer.ownerDocument.addEventListener('keydown', this.onKey);
    void this.load();
  }

  exit(): void {
    this.gone = true;
    this.observer?.disconnect();
    this.unwatch?.();
    if (this.onKey !== undefined) this.layer?.ownerDocument.removeEventListener('keydown', this.onKey);
  }

  private async load(): Promise<void> {
    const [state] = await Promise.all([getState(this.saveId), this.readGlint()]);
    if (state.ok) {
      this.view = state.value;
      this.links.sync(state.value);
    }
    const found = this.found;
    this.found = null;
    if (found !== null && state.ok) [this.table, this.lines] = [found.table, tableOf(found.place, found.table)];
    this.draw();
    if (found?.over != null && state.ok && this.stack.top() === this) this.reopen(state.value, found.over, found.walk);
  }

  /** Opens the sheet or working a reload found over the room, if it can still be opened. */
  private reopen(view: StateView, over: Screen, walk: WalkView | null): void {
    const { openWindow, openJars } = this.actions(view);
    const counter = counterFrom(view);
    reopenOver(over, backRoomFrom(view), {
      window: openWindow, jars: openJars,
      end: () => this.stack.push(new EndSheet(this.stack, counter, this.links.send)),
      calendar: (wait) => this.stack.push(new CalendarSheet(this.stack, counter, this.links.send, wait)),
      grimoire: (at) => this.stack.push(new GrimoireSheet(this.stack, view.save_id, fetch, at)),
      letGo: (ask) => this.stack.push(new LetItGoSheet(this.stack, ask, this.links.send, counter.commands)),
      release: (work) => this.releaseSheet(view, work),
      renew: (renew) => this.renewSheet(view, renew),
      work: (work, plan) => this.openWork(view, work, null, plan),
    }, walk);
  }

  private async readGlint(): Promise<void> {
    const jars = await getJars();
    this.glint = jars.ok && jars.value.some((j) => j.unseen);
  }

  private actions(view: StateView): RoomActions {
    const counter = counterFrom(view);
    return {
      openWork: (work, control) => this.openWork(view, work, control),
      renew: (renew) => this.renewSheet(view, renew),
      unthreadNow: (work) => this.releaseSheet(view, work),
      letItGo: (ask) => this.stack.push(new LetItGoSheet(this.stack, ask, this.links.send, counter.commands)),
      stayUp: (control) => void this.send(view, control, 'stay_up', {}),
      openCalendar: () => this.stack.push(new CalendarSheet(this.stack, counter, this.links.send)),
      openWindow: () => this.stack.push(new WindowSheet(this.stack, counter)),
      openGrimoire: () => this.stack.push(new GrimoireSheet(this.stack, counter.saveId)),
      openJars: () => this.stack.push(new JarSheet(this.stack, () => { this.glint = false; this.draw(); })),
      endSlot: endAsker(() => this.stack, () => (this.view?.commands === counter.commands ? counter : null), () => !this.sending, this.links.send),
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
      [this.table, this.lines] = line === null ? [null, []] : ['note', [shopLine(intro, line)]];
      this.links.sync(outcome.result.state);
      this.draw();
      this.stack.kept();
    }
    then();
  }

  private draw(): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const doc = layer.ownerDocument;
    const view = this.view;
    if (view === null) {
      layer.replaceChildren(el(doc, 'div', 'counter back', el(doc, 'p', 'notice', DOWN_LINE),
        actionButton(doc, 'to_counter', {}, 'obj door-back', () => this.toCounter())));
      return;
    }
    const focused = layer.querySelector<HTMLElement>(':focus')?.dataset['visit'];
    layer.replaceChildren(drawBackRoom(doc, counterFrom(view), backRoomFrom(view), this.lines, this.actions(view), this.glint));
    fitPegs(layer);
    const again = focused === undefined ? null : layer.querySelector<HTMLElement>(`[data-visit="${focused}"]`);
    (again ?? layer.querySelector<HTMLElement>('.work-slip:not([aria-disabled])') ?? layer.querySelector<HTMLElement>('.door-back'))?.focus();
  }

  /** Lays the working's surface over the room; `plan` is what a reload found pencilled on it, and whether its walk-through
   * was open. */
  private openWork(view: StateView, work: WorkFacts | ReleaseFacts | CallFacts | ForgetFacts, control: HTMLElement | null,
    plan: Plans = {}): void {
    if (this.sending) return;
    this.sending = true;
    const at = { saveId: view.save_id, commands: view.commands };
    const settle = (outcome: Outcome | null): void => this.settle(outcome);
    const walked = plan.walked !== undefined;
    const opening = !('kind' in work) ? openThreading(this.stack, { ...at, job: work }, settle, fetch, plan.ring, walked)
      : work.kind === 'release' ? openUnthreading(this.stack, { ...at, job: work }, settle, fetch, plan.list, plan.walked?.unthreading ?? null)
        : work.kind === 'call' ? openBottle(this.stack, { ...at, job: work }, settle, fetch, plan.list, walked)
          : openForgetting(this.stack, { ...at, job: work }, settle, fetch, plan.burn, walked);
    void opening
      .then((opened) => {
        this.sending = false;
        if (opened) return;
        this.lines = [shopLine('down', DOWN_LINE)];
        this.draw();
      });
  }

  private renewSheet(view: StateView, renew: RenewFacts): void {
    void this.openRing(view, () => getRingCord(view.save_id, renew.ring), (cord) => renewScreen(backRoomFrom(view), renew, cord),
      (control) => this.send(view, control, 'renew', { ring: renew.ring }));
  }

  private releaseSheet(view: StateView, work: ReleaseFacts): void {
    void this.openRing(view, () => getUnthreading(view.save_id, work.release), (cord) => releaseScreen(backRoomFrom(view), work, cord),
      (control) => this.send(view, control, 'unthread', { visit: work.visit, charms: [] }));
  }

  /** Lays a ring's screen over the room, its cord fetched first by `cordOf`: the ring's, or for a one-tap releasing its case's, which also says what comes off (a ring with none written is drawn as the wall hangs it);
   * `send` does its working from the sheet's button, and the sheet closes once the command was heard. */
  private async openRing(view: StateView, cordOf: () => Promise<Answer<UnthreadingView>>, screenOf: (cord: UnthreadingView | null) => RingScreen,
    send: (control: HTMLElement) => Promise<boolean>): Promise<void> {
    if (this.sending) return;
    this.sending = true;
    const cord = await cordOf();
    this.sending = false;
    if (this.stack.top() !== this) return;
    const sheet: RingSheet = new RingSheet(this.stack, screenOf(cord.ok ? cord.value : null), (control) => {
      void send(control).then((done) => { if (done) this.stack.remove(sheet); });
    });
    this.stack.push(sheet);
  }

  /** Staying up, and the one-tap workings a ring's screen offers (renewing a ring, a releasing with one winning charm
   * set): the command is sent here, and the room redraws from the state it returns. True when the server heard it. */
  private async send(view: StateView, control: HTMLElement, kind: 'stay_up' | 'renew' | 'unthread',
    payload: Record<string, string | readonly string[]>): Promise<boolean> {
    if (this.sending) return false;
    this.sending = true;
    const outcome = await postCommand(view.save_id, view.commands, kind, payload);
    this.sending = false;
    if (this.gone) {
      this.settle(outcome);
      return true;
    }
    if (outcome.kind === 'refused' || outcome.kind === 'down') {
      refuse(control);
      return false;
    }
    // A server error or a full day is said over the ring's sheet, since the room's table lies under it.
    if ((outcome.kind === 'failed' && saidOver(control, this.layer, FAILED_LINE))
      || (outcome.kind === 'limited' && saidOver(control, this.layer, FULL_DAY_LINE))) return false;
    this.settle(outcome);
    return outcome.kind !== 'failed';
  }

  /** What the threading came to: a tied ring redraws the room from the state it returned; a stale log reloads. */
  private settle(outcome: Outcome | null): void {
    if (this.gone) return outcome === null ? undefined : this.links.late(outcome);
    if (outcome?.kind === 'played') {
      this.view = outcome.result.state;
      [this.table, this.lines] = ['said', outcome.result.said];
      this.links.sync(outcome.result.state);
      this.draw();
      this.stack.kept();
      void this.readGlint().then(() => this.draw());
    } else if (outcome?.kind === 'stale') {
      void this.load();
    } else if (outcome?.kind === 'limited' || outcome?.kind === 'failed' || outcome?.kind === 'down') {
      this.lines = [shopLine(outcome.kind, outcome.kind === 'limited' ? FULL_DAY_LINE : outcome.kind === 'down' ? DOWN_LINE : FAILED_LINE)];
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
