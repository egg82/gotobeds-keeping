// The forgetting surface over the back room (`backroom/working.ts` lays it): the asker's bundle at the hearth. Where to
// light, what to wet and which tie to cut are pencilled for free and read live; only lighting goes to the server, as
// the `burn` command, and what it costs (a memory per herb burnt, each label named) is shown beside the control first.
import './forgetting.css';
import type { ForgettingView, Screen } from '../api';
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
  private pencil: Plan;

  /** `pencilled`: where to light, what to wet and which tie to cut as a reload found them; each is kept while it is
   * still one of this bundle's herbs or ties. */
  constructor(stack: StateStack, private readonly work: Work, onDone: Done, pencilled?: Plan, walked = false) {
    super(stack, onDone, walked);
    const herb = (id: string | null | undefined): string | null => (work.table.herbs.some((h) => h.id === id) ? id ?? null : null);
    const tie = pencilled?.cut ?? null;
    this.pencil = { light: herb(pencilled?.light), wet: herb(pencilled?.wet), cut: work.table.ties.some((t) => t.id === tie) ? tie : null };
  }

  protected plan(walked: boolean): Screen {
    return { screen: 'forgetting', visit: this.work.job.visit, ...this.pencil, walked };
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
    const { locked } = this;
    const hand: Hand = { plan: this.pencil, reading: readingOf(table, this.pencil), guided: this.guided, locked,
      memories: this.work.job.blanks.length,
      step: this.guided && !locked ? currentStep(table.guide, this.pencil) : null };
    return { table, hand, act: (action, control) => this.act(action, control) };
  }

  protected surface(doc: Document, walking: boolean, leave: Leave): HTMLElement {
    return drawSurface(doc, this.ui(), this.work.job, walking, leave);
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    if (action.kind === 'commit') {
      const { visit } = this.work.job;
      void this.commit(control, this.work, 'burn', { visit, light: this.pencil.light ?? '', wet: this.pencil.wet, cut: this.pencil.cut });
      return;
    }
    this.pencil = after(this.pencil, action);
    traceStep(control, action.kind === 'clear');
    this.draw(control.dataset['key'] ?? '');
  }
}
