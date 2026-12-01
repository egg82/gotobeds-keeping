// The releasing surface as a page state pushed over the back room: it takes the screen alone (docs/decisions.md,
// "Minigames teach by trying, not by text"). Charms are pencilled off for free and read live; only unthreading goes to
// the server, as the `unthread` command, and what it costs (the morning slept through, who comes later) is shown beside
// the control before it is tapped.
import '../threading/threading.css';
import './unthreading.css';
import '../counter/counter.css';
import '../counter/talk/talk.css';
import { postCommand, type Outcome, type UnthreadingView } from '../api';
import { refuse } from '../counter/dom';
import { applyScale, scaleFor } from '../counter/scale';
import type { PageState, StateStack } from '../shell/stack';
import type { Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Hand } from './guide';
import { readingOf, type Plan } from './reading';

/** A commission's owed releasing as the surface names it. */
export interface Job {
  visit: string;
  release: string;
  /** The case's guided First plays: the first releasing the shopkeeper does. */
  guided: boolean;
  title: string;
  who: string;
  due: string;
  /** "Takes the night · You'll sleep through tomorrow morning", from the API's release work: exactly what it costs. */
  price: string;
  /** Who the slept-through morning would have brought, coming in the afternoon instead; empty when nobody. */
  later: string;
}

export interface Work {
  saveId: number;
  /** The save's command count: the `after` of the commit. */
  commands: number;
  job: Job;
  table: UnthreadingView;
}

/** The server's answer to the unthread (played or stale), or null when the player left without unthreading. */
export type Done = (outcome: Outcome | null) => void;

export class UnthreadingState implements PageState {
  readonly covers = true;
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private plan: Plan = [];
  /** A releasing waiting on its walk-through: the server's answer, held until the player goes back. */
  private held: Outcome | null = null;
  private sending = false;

  constructor(private readonly stack: StateStack, private readonly work: Work, private readonly onDone: Done) {}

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
    const hand: Hand = { plan: this.plan, reading: readingOf(table, this.plan), hours: table.hours, guided: this.guided,
      locked, step: this.guided && !locked ? currentStep(table.guide, this.plan) : null };
    return { table, hand, act: (action, control) => this.act(action, control) };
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
      case 'take':
        this.plan = [...this.plan, action.charm];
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

  private async commit(control: HTMLElement): Promise<void> {
    this.sending = true;
    const { saveId, commands, job } = this.work;
    const outcome = await postCommand(saveId, commands, 'unthread', { visit: job.visit, charms: this.plan });
    this.sending = false;
    if (outcome.kind === 'refused' || outcome.kind === 'down') {
      refuse(control); // a plan that does not release, or a shop that cannot be reached: the plan stays for another try
    } else if (outcome.kind === 'played' && this.guided) {
      this.held = outcome;
      this.draw('');
    } else {
      this.held = outcome;
      this.finish();
    }
  }

  /** Back to the room without unthreading: the pencilled plan is dropped. */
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
