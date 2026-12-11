// The witch bottle surface over the back room (`backroom/working.ts` lays it), or for an everyday bottle (the table's
// `everyday`) straight over the counter, in a crock. Layers go in for free and read live; only sealing goes to the server,
// as the `call_back` command (`bottle` for an everyday one), and what it costs (the night and the years, or the hour) is
// shown beside the control before it is tapped.
import './bottle.css';
import type { BottleView, LineView, Outcome, Screen } from '../api';
import type { Room } from '../actions/working';
import type { Hearing } from '../shell/stack';
import type { Figure, Part } from '../counter/figure';
import { keptList, WorkingState, type Done, type Leave } from '../backroom/working';
import type { StateStack } from '../shell/stack';
import type { Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Hand } from './guide';
import { readingOf, type Plan } from './reading';
import { refuse } from '../counter/dom';
import { traceStep } from '../telemetry';

export type { Done } from '../backroom/working';

/** A commission's owed calling back, or a counter visitor's everyday bottle, as the surface names it. */
export interface Job {
  visit: string;
  calling: string;
  title: string;
  who: string;
  due: string;
  /** "Takes 6 h · −3 years", from the API's call work, or "Takes 1 h" for an everyday bottle: exactly what it costs. */
  price: Part[];
  /** "−3 years" ("Takes 1 h" for an everyday bottle): shown again on the guide's seal step, so the price is named before
   * it is paid. */
  years: Figure;
  /** What the shop holds of each stock item a layer can use up (the sundew), by id. */
  held: Record<string, number>;
  /** The first case of its working the save has met: its guided First plays. */
  first: boolean;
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
  hearing(): Partial<Hearing> {
    return { place: this.work.table.everyday ? 'shop' : 'back' };
  }
  private pencil: Plan;
  /** What the asker said to the seal that last missed: gone once the plan changes. */
  private miss: LineView | null = null;

  /** `pencilled`: the layers put in as a reload found them, kept while each is still one of this case's items. */
  constructor(stack: StateStack, private readonly work: Work, onDone: Done, pencilled?: readonly string[], walked = false) {
    super(stack, onDone, walked);
    const kept = keptList(pencilled, work.table.items.map((i) => i.id), work.table.layers, false);
    const { laid } = work.table;
    this.pencil = laid.every((id, at) => kept[at] === id) ? kept : [...laid];
  }

  protected plan(walked: boolean): Screen {
    return { screen: 'bottle', visit: this.work.job.visit, plan: [...this.pencil], walked };
  }

  private get guided(): boolean {
    return this.work.job.first && this.work.table.guide.length > 0;
  }

  /** A guided First runs: Undo and Start again are not offered. */
  protected get firstRuns(): boolean {
    return this.guided;
  }

  protected get walks(): boolean {
    return this.guided && this.work.table.done !== '';
  }

  private ui(): Ui {
    const { table, job } = this.work;
    const { locked } = this;
    const hand: Hand = { plan: this.pencil, reading: readingOf(table, this.pencil), layers: table.layers, laid: table.laid.length,
      guided: this.guided, locked, miss: this.miss,
      step: this.guided && !locked ? currentStep(table.guide, this.pencil, table.laid.length) : null };
    return { table, hand, held: job.held, act: (action, control) => this.act(action, control) };
  }

  private get room(): Room {
    return this.work.table.everyday ? 'counter' : 'back room';
  }

  protected surface(doc: Document, walking: boolean, leave: Leave): HTMLElement {
    return drawSurface(doc, this.ui(), this.work.job, walking, leave, this.room);
  }

  protected refused(control: HTMLElement, outcome: Extract<Outcome, { kind: 'refused' }>): void {
    if (outcome.line === null) return super.refused(control, outcome);
    this.miss = outcome.line;
    this.draw('seal');
    const seal = this.layer?.querySelector<HTMLElement>('[data-key="seal"]');
    if (seal) refuse(seal);
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    switch (action.kind) {
      case 'seal':
        if (this.work.table.everyday) void this.commit(control, this.work, 'daylight', { visit: this.work.job.visit, plan: this.pencil });
        else void this.commit(control, this.work, 'call_back', { visit: this.work.job.visit, layers: this.pencil });
        return;
      case 'add':
        this.pencil = [...this.pencil, action.item];
        break;
      case 'undo':
        this.pencil = this.pencil.slice(0, -1);
        break;
      case 'clear':
        this.pencil = this.pencil.slice(0, this.work.table.laid.length);
        break;
    }
    this.miss = null;
    traceStep(control, action.kind === 'undo' || action.kind === 'clear');
    this.draw(control.dataset['key'] ?? '');
  }
}
