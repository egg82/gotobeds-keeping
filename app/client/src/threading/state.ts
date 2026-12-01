// The threading surface as a page state pushed over the back room: it takes the screen alone (docs/decisions.md,
// "Minigames teach by trying, not by text"). Charms are threaded in pencil for free and read live; only tying off goes
// to the server, as the `thread` or `renew` command, and what it costs is shown beside the control before it is tapped.
import './threading.css';
import '../counter/counter.css';
import '../counter/talk/talk.css';
import { postCommand, type Outcome, type ThreadingView } from '../api';
import { refuse } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import type { PageState, StateStack } from '../shell/stack';
import { uiOf, type Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Hand } from './guide';
import { emptyRing, readingOf, type Ring } from './reading';

/** What tying off sends: a commission's owed threading, or renewing a slack ring on the wall. */
export type Tie = { kind: 'thread'; visit: string } | { kind: 'renew'; ring: string };

/** The night's work as the surface names it. */
export interface Job {
  tie: Tie;
  threading: string;
  /** The case's guided First plays, when it has one: a keeping's lesson, not repeated for a renewal once one is paid. */
  guided: boolean;
  title: string;
  who: string;
  due: string;
  /** What tying off costs, from the API's night work: shown before the commit, and exactly what it takes. */
  price: string;
}

export interface Work {
  saveId: number;
  /** The save's command count: the `after` of the commit. */
  commands: number;
  job: Job;
  table: ThreadingView;
}

/** The server's answer to the tie (played or stale), or null when the player left without tying off. */
export type Done = (outcome: Outcome | null) => void;

export class ThreadingState implements PageState {
  readonly covers = true;
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private ring: Ring;
  private picked: string | null = null;
  /** A tied ring waiting on its walk-through: the server's answer, held until the player goes back. */
  private held: Outcome | null = null;
  private sending = false;

  constructor(private readonly stack: StateStack, private readonly work: Work, private readonly onDone: Done) {
    this.ring = emptyRing(work.table);
  }

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('threading-layer');
    this.observer = new ResizeObserver(() => applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight)));
    this.observer.observe(layer);
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    this.onKey = (e) => { if (e.key === 'Escape' && !this.guided && this.held === null) this.leave(); };
    layer.ownerDocument.addEventListener('keydown', this.onKey);
    this.draw('');
  }

  exit(): void {
    this.observer?.disconnect();
    if (this.onKey !== undefined) this.layer?.ownerDocument.removeEventListener('keydown', this.onKey);
  }

  private get guided(): boolean {
    return this.work.job.guided && this.work.table.guide.length > 0;
  }

  private ui(): Ui {
    const { table } = this.work;
    const locked = this.held !== null;
    const hand: Hand = { ring: this.ring, picked: this.picked, guided: this.guided, locked,
      step: this.guided && !locked ? currentStep(table.guide, this.ring) : null };
    return uiOf(table, hand, readingOf(table, this.ring), (action, control) => this.act(action, control));
  }

  /** Draws the surface whole, and puts focus back on the control it was on (else the glowing one). */
  private draw(focusKey: string): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const leave = { back: () => this.leave(), done: () => this.finish() };
    const rulesOpen = layer.querySelector<HTMLDetailsElement>('details.rules')?.open ?? false;
    const surface = drawSurface(layer.ownerDocument, this.ui(), this.work.job, this.held !== null, leave);
    layer.replaceChildren(surface);
    const rules = surface.querySelector<HTMLDetailsElement>('details.rules');
    if (rules !== null) rules.open = rulesOpen;
    const again = focusKey === '' ? null : surface.querySelector<HTMLElement>(`[data-key="${focusKey}"]`);
    (surface.querySelector<HTMLElement>('.target') ?? again ?? surface.querySelector<HTMLElement>('button'))?.focus();
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    switch (action.kind) {
      case 'commit':
        void this.commit(control);
        return;
      case 'pick':
        this.picked = this.picked === action.charm ? null : action.charm;
        break;
      case 'place':
        this.ring = this.ring.map((c, i) => (i === action.at ? this.picked : c));
        this.picked = null;
        break;
      case 'lift':
        this.ring = this.ring.map((c, i) => (i === action.at ? null : c));
        break;
      case 'clear':
        this.ring = emptyRing(this.work.table);
        this.picked = null;
        break;
    }
    this.draw(control.dataset['key'] ?? '');
  }

  private async commit(control: HTMLElement): Promise<void> {
    const charms = this.ring.filter((c): c is string => c !== null);
    if (charms.length !== this.ring.length) return;
    this.sending = true;
    const { saveId, commands, job } = this.work;
    const payload: Record<string, string | readonly string[]> =
      job.tie.kind === 'thread' ? { visit: job.tie.visit, charms } : { ring: job.tie.ring, charms };
    const outcome = await postCommand(saveId, commands, job.tie.kind, payload);
    this.sending = false;
    if (outcome.kind === 'refused' || outcome.kind === 'down') {
      refuse(control); // a ring that does not hold, or a shop that cannot be reached: the ring stays for another try
    } else if (outcome.kind === 'played' && this.guided) {
      this.held = outcome;
      this.draw('');
    } else {
      this.held = outcome;
      this.finish();
    }
  }

  /** Back to the room without tying off: the pencilled ring is dropped. */
  private leave(): void {
    this.stack.pop();
    this.onDone(null);
  }

  /** Back to the room, handing it what the server answered. */
  private finish(): void {
    const outcome = this.held;
    if (outcome === null) return;
    this.stack.pop();
    this.onDone(outcome);
  }
}
