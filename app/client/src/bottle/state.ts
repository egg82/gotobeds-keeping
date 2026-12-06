// The witch bottle surface over the back room (`backroom/working.ts` lays it). Layers go in for free and read live; only
// sealing goes to the server, as the `call_back` command, and what it costs (the night, the years) is shown beside the
// control before it is tapped.
import './bottle.css';
import type { BottleView, Screen } from '../api';
import type { Figure, Part } from '../counter/figure';
import { keptList, WorkingState, type Done, type Leave } from '../backroom/working';
import type { StateStack } from '../shell/stack';
import type { Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Hand } from './guide';
import { readingOf, type Plan } from './reading';
import { traceStep } from '../telemetry';

export type { Done } from '../backroom/working';

/** A commission's owed calling back as the surface names it. */
export interface Job {
  visit: string;
  calling: string;
  title: string;
  who: string;
  due: string;
  /** "Takes 6 h · −3 years", from the API's call work: exactly what it costs. */
  price: Part[];
  /** "−3 years": shown again on the guide's seal step, so the price is named before it is paid. */
  years: Figure;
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

export class BottleState extends WorkingState {
  trace() { return { screen: 'bottle', case: this.work.table.id }; }
  private pencil: Plan;

  /** `pencilled`: the layers put in as a reload found them, kept while each is still one of this case's items. */
  constructor(stack: StateStack, private readonly work: Work, onDone: Done, pencilled?: readonly string[], walked = false) {
    super(stack, onDone, walked);
    this.pencil = keptList(pencilled, work.table.items.map((i) => i.id), work.table.layers, false);
  }

  protected plan(walked: boolean): Screen {
    return { screen: 'bottle', visit: this.work.job.visit, plan: [...this.pencil], walked };
  }

  private get guided(): boolean {
    return this.work.table.guide.length > 0;
  }

  /** A guided First (a guide ending in a seal) runs: Undo and Start again are not offered. */
  protected get firstRuns(): boolean {
    return this.work.table.guide.some((s) => s.act === 'seal');
  }

  protected get walks(): boolean {
    return this.work.table.done !== '';
  }

  private ui(): Ui {
    const { table, job } = this.work;
    const { locked } = this;
    const hand: Hand = { plan: this.pencil, reading: readingOf(table, this.pencil), layers: table.layers, guided: this.guided,
      locked, step: this.guided && !locked ? currentStep(table.guide, this.pencil) : null };
    return { table, hand, held: job.held, act: (action, control) => this.act(action, control) };
  }

  protected surface(doc: Document, walking: boolean, leave: Leave): HTMLElement {
    return drawSurface(doc, this.ui(), this.work.job, walking, leave);
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    switch (action.kind) {
      case 'seal':
        void this.commit(control, this.work, 'call_back', { visit: this.work.job.visit, layers: this.pencil });
        return;
      case 'add':
        this.pencil = [...this.pencil, action.item];
        break;
      case 'undo':
        this.pencil = this.pencil.slice(0, -1);
        break;
      case 'clear':
        this.pencil = [];
        break;
    }
    traceStep(control, action.kind === 'undo' || action.kind === 'clear');
    this.draw(control.dataset['key'] ?? '');
  }
}
