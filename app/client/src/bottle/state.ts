// The witch bottle surface as a page state pushed over the back room: it takes the screen alone (docs/decisions.md,
// "Minigames teach by trying, not by text"). Layers go in for free and read live; only sealing goes to the server, as the
// `call_back` command, and what it costs (the night, the years) is shown beside the control before it is tapped.
import '../threading/threading.css';
import './bottle.css';
import '../counter/counter.css';
import '../counter/talk/talk.css';
import { postCommand, type BottleView, type Outcome } from '../api';
import { refuse } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import type { PageState, StateStack } from '../shell/stack';
import type { Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Hand } from './guide';
import { readingOf, type Plan } from './reading';

/** A commission's owed calling back as the surface names it. */
export interface Job {
  visit: string;
  calling: string;
  title: string;
  who: string;
  due: string;
  /** "Takes the night · costs 3 years", from the API's call work: exactly what it costs. */
  price: string;
  /** "Sealing it costs 3 years.": said again on the guide's seal step, so the price is named before it is paid. */
  years: string;
  /** What the shop holds of each stock item a layer can use up (the sundew), by id. */
  held: Record<string, number>;
}

export interface Work {
  saveId: number;
  /** The save's command count: the `after` of the seal. */
  commands: number;
  job: Job;
  table: BottleView;
}

/** The server's answer to the seal (played or stale), or null when the player left without sealing. */
export type Done = (outcome: Outcome | null) => void;

export class BottleState implements PageState {
  readonly covers = true;
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private plan: Plan = [];
  /** A calling back waiting on its walk-through: the server's answer, held until the player goes back. */
  private held: Outcome | null = null;
  private sending = false;

  constructor(private readonly stack: StateStack, private readonly work: Work, private readonly onDone: Done) {}

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('threading-layer');
    this.observer = new ResizeObserver(() => applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight)));
    this.observer.observe(layer);
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    this.onKey = (e) => { if (e.key === 'Escape' && !this.firstRuns && this.held === null) this.leave(); };
    layer.ownerDocument.addEventListener('keydown', this.onKey);
    this.draw('');
  }

  exit(): void {
    this.observer?.disconnect();
    if (this.onKey !== undefined) this.layer?.ownerDocument.removeEventListener('keydown', this.onKey);
  }

  private get guided(): boolean {
    return this.work.table.guide.length > 0;
  }

  /** A guided First (a guide ending in a seal) runs: there is no leaving it half done. */
  private get firstRuns(): boolean {
    return this.work.table.guide.some((s) => s.act === 'seal');
  }

  private ui(): Ui {
    const { table, job } = this.work;
    const locked = this.held !== null;
    const hand: Hand = { plan: this.plan, reading: readingOf(table, this.plan), layers: table.layers, guided: this.guided,
      locked, step: this.guided && !locked ? currentStep(table.guide, this.plan) : null };
    return { table, hand, held: job.held, act: (action, control) => this.act(action, control) };
  }

  /** Draws the surface whole, and puts focus back on the control it was on (else the glowing one). */
  private draw(focusKey: string): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const leave = { back: () => this.leave(), done: () => this.finish(), firstRuns: this.firstRuns };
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
      case 'seal':
        void this.seal(control);
        return;
      case 'add':
        this.plan = [...this.plan, action.item];
        break;
      case 'undo':
        this.plan = this.plan.slice(0, -1);
        break;
      case 'clear':
        this.plan = [];
        break;
    }
    this.draw(control.dataset['key'] ?? '');
  }

  private async seal(control: HTMLElement): Promise<void> {
    this.sending = true;
    const { saveId, commands, job } = this.work;
    const outcome = await postCommand(saveId, commands, 'call_back', { visit: job.visit, layers: this.plan });
    this.sending = false;
    if (outcome.kind === 'refused' || outcome.kind === 'down') {
      refuse(control); // a bottle calling the wrong thing, no sundew, or a shop that cannot be reached: the bottle stays
    } else if (outcome.kind === 'played' && this.work.table.walk.length > 0) {
      this.held = outcome;
      this.draw('');
    } else {
      this.held = outcome;
      this.finish();
    }
  }

  /** Back to the room without sealing: the pencilled bottle is dropped. */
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
