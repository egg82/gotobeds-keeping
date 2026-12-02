// The forgetting surface over the back room (`backroom/working.ts` lays it): the asker's bundle at the hearth. Where to
// light, what to wet and which tie to cut are pencilled for free and read live; only lighting goes to the server, as
// the `burn` command, and what it costs (a memory per herb burnt, each label named) is shown beside the control first.
import './forgetting.css';
import type { ForgettingView } from '../api';
import type { Part } from '../counter/figure';
import { WorkingState, type Done, type Leave } from '../backroom/working';
import type { StateStack } from '../shell/stack';
import type { Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { after, currentStep, type Action, type Hand } from './guide';
import { readingOf, type Plan } from './reading';
import { traceStep } from '../telemetry';

export type { Done } from '../backroom/working';

/** A commission's owed forgetting as the surface names it. */
export interface Job {
  visit: string;
  forgetting: string;
  title: string;
  who: string;
  due: string;
  /** "Takes the night", and whether it sticks the water mark, from the API's forget work. */
  price: Part[];
  /** The remedies whose labels go blank, in the order memories are spent (the API's `blanks`). */
  blanks: string[];
}

export interface Work {
  saveId: number;
  /** The save's command count: the `after` of the burn. */
  commands: number;
  job: Job;
  table: ForgettingView;
}

export class ForgettingState extends WorkingState {
  trace() { return { screen: 'forgetting', case: this.work.table.id }; }
  private plan: Plan = { light: null, wet: null, cut: null };

  constructor(stack: StateStack, private readonly work: Work, onDone: Done) {
    super(stack, onDone);
  }

  private get guided(): boolean {
    return this.work.table.guide.length > 0;
  }

  protected get firstRuns(): boolean {
    return this.guided;
  }

  protected get walks(): boolean {
    return this.work.table.done !== '';
  }

  private ui(): Ui {
    const { table } = this.work;
    const locked = this.held !== null;
    const hand: Hand = { plan: this.plan, reading: readingOf(table, this.plan), guided: this.guided, locked,
      memories: this.work.job.blanks.length,
      step: this.guided && !locked ? currentStep(table.guide, this.plan) : null };
    return { table, hand, act: (action, control) => this.act(action, control) };
  }

  protected surface(doc: Document, walking: boolean, leave: Leave): HTMLElement {
    return drawSurface(doc, this.ui(), this.work.job, walking, leave);
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    if (action.kind === 'commit') {
      const { visit } = this.work.job;
      void this.commit(control, this.work, 'burn', { visit, light: this.plan.light ?? '', wet: this.plan.wet, cut: this.plan.cut });
      return;
    }
    this.plan = after(this.plan, action);
    traceStep(control, action.kind === 'clear');
    this.draw(control.dataset['key'] ?? '');
  }
}
