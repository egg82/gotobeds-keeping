// The threading surface as a page state pushed over the back room: it takes the screen alone (docs/decisions.md,
// "Minigames teach by trying, not by text"). Charms are threaded in pencil for free and read live; only tying off goes
// to the server, as the `thread` or `renew` command, and what it costs is shown beside the control before it is tapped.
import type { ThreadingView } from '../api';
import { WorkingState, type Done, type Leave } from '../backroom/working';
import type { StateStack } from '../shell/stack';
import { uiOf, type Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Hand } from './guide';
import { emptyRing, readingOf, type Ring } from './reading';
import { traceStep } from '../telemetry';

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

export type { Done } from '../backroom/working';

export class ThreadingState extends WorkingState {
  trace() { return { screen: 'threading', case: this.work.table.id }; }
  private ring: Ring;
  private picked: string | null = null;

  constructor(stack: StateStack, private readonly work: Work, onDone: Done) {
    super(stack, onDone);
    this.ring = emptyRing(work.table);
  }

  private get guided(): boolean {
    return this.work.job.guided && this.work.table.guide.length > 0;
  }

  protected get firstRuns(): boolean {
    return this.guided;
  }

  protected get walks(): boolean {
    return this.guided;
  }

  private ui(): Ui {
    const { table } = this.work;
    const locked = this.held !== null;
    const hand: Hand = { ring: this.ring, picked: this.picked, guided: this.guided, locked,
      step: this.guided && !locked ? currentStep(table.guide, this.ring) : null };
    return uiOf(table, hand, readingOf(table, this.ring), (action, control) => this.act(action, control));
  }

  protected surface(doc: Document, walking: boolean, leave: Leave): HTMLElement {
    return drawSurface(doc, this.ui(), this.work.job, walking, leave);
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    switch (action.kind) {
      case 'commit':
        this.tie(control);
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
    traceStep(control, action.kind === 'lift' || action.kind === 'clear');
    this.draw(control.dataset['key'] ?? '');
  }

  /** Ties off a full ring: a ring that does not hold, or a shop that cannot be reached, shakes the control and stays. */
  private tie(control: HTMLElement): void {
    const charms = this.ring.filter((c): c is string => c !== null);
    if (charms.length !== this.ring.length) return;
    const { job } = this.work;
    void this.commit(control, this.work, job.tie.kind,
      job.tie.kind === 'thread' ? { visit: job.tie.visit, charms } : { ring: job.tie.ring, charms });
  }
}
