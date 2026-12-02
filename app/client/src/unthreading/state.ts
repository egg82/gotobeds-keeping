// The releasing surface as a page state pushed over the back room: it takes the screen alone (docs/decisions.md,
// "Minigames teach by trying, not by text"). Charms are pencilled off for free and read live; only unthreading goes to
// the server, as the `unthread` command, and what it costs (the morning slept through, who comes later) is shown beside
// the control before it is tapped.
import '../threading/threading.css';
import './unthreading.css';
import type { UnthreadingView } from '../api';
import type { Part } from '../counter/figure';
import { WorkingState, type Done, type Leave } from '../backroom/working';
import type { StateStack } from '../shell/stack';
import type { Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Hand } from './guide';
import { liveOf, readingOf, type Plan } from './reading';
import { traceStep } from '../telemetry';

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
  price: Part[];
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

export type { Done } from '../backroom/working';

export class UnthreadingState extends WorkingState {
  trace() { return { screen: 'unthreading', case: this.work.table.id }; }
  private plan: Plan = [];

  constructor(stack: StateStack, private readonly work: Work, onDone: Done) {
    super(stack, onDone);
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
    const hand: Hand = { plan: this.plan, reading: readingOf(table, this.plan), hours: table.hours, live: liveOf(table),
      guided: this.guided, locked, step: this.guided && !locked ? currentStep(table.guide, this.plan) : null };
    return { table, hand, act: (action, control) => this.act(action, control) };
  }

  protected surface(doc: Document, walking: boolean, leave: Leave): HTMLElement {
    return drawSurface(doc, this.ui(), this.work.job, walking, leave);
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    switch (action.kind) {
      case 'commit':
        void this.commit(control, this.work, 'unthread', { visit: this.work.job.visit, charms: this.plan });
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
    traceStep(control, action.kind === 'undo' || action.kind === 'clear');
    this.draw(control.dataset['key'] ?? '');
  }
}
