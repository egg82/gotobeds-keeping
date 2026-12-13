// The forgetting surface over the back room (`backroom/working.ts` lays it): the asker's bundle at the hearth. Where to
// light, what to wet and which tie to cut are pencilled for free and read live; only lighting goes to the server, as
// the `burn` command, and what it costs (a memory per herb burnt, each label named) is shown beside the control first.
// A smoke (the table's `everyday`) is the same bundle bound at the counter for the household to light: it takes the screen
// straight over the counter, commits `daylight` for the serve hour and costs no memory.
import './forgetting.css';
import type { ForgettingView, LineView, Outcome, Screen } from '../api';
import type { Room } from '../actions/working';
import type { Part } from '../counter/figure';
import { WorkingState, type Done, type Leave } from '../backroom/working';
import { refuse } from '../counter/dom';
import type { Hearing, StateStack } from '../shell/stack';
import type { Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { after, currentStep, retiedBy, type Action, type Hand } from './guide';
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
  /** "Takes the night", and whether it sticks the water mark, from the API's forget work; for a smoke, the serve hour. */
  price: Part[];
  /** The remedies whose labels go blank, in the order memories are spent (the API's `blanks`). */
  blanks: string[];
  /** The first case of its working the save has met: its guided First plays. */
  first: boolean;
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
  hearing(): Partial<Hearing> {
    return { place: this.work.table.everyday ? 'shop' : 'back' };
  }
  private pencil: Plan;
  /** What the asker said to the smoke that last missed: gone once the plan changes. */
  private miss: LineView | null = null;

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
    return this.work.job.first && this.work.table.guide.length > 0;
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
    const hand: Hand = { plan: this.pencil, reading: readingOf(table, this.pencil), guided: this.guided, locked, miss: this.miss,
      memories: this.work.job.blanks.length,
      step: this.guided && !locked ? currentStep(table.guide, this.pencil) : null };
    return { table, hand, act: (action, control) => this.act(action, control) };
  }

  protected surface(doc: Document, walking: boolean, leave: Leave): HTMLElement {
    return drawSurface(doc, this.ui(), this.work.job, walking, leave, this.room);
  }

  private get room(): Room {
    return this.work.table.everyday ? 'counter' : 'back room';
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    if (action.kind === 'commit') {
      const { visit } = this.work.job;
      const { light, wet, cut } = this.pencil;
      if (this.work.table.everyday) void this.commit(control, this.work, 'daylight', { visit, plan: [light ?? '', wet ?? '', cut ?? ''] });
      else void this.commit(control, this.work, 'burn', { visit, light: light ?? '', wet, cut });
      return;
    }
    const retied = retiedBy(this.pencil, action);
    this.pencil = after(this.pencil, action);
    this.miss = null;
    traceStep(control, action.kind === 'clear');
    this.draw(control.dataset['key'] ?? '');
    if (retied !== null) this.pulse(`tie-${retied}`);
  }

  /** Shakes the control `key` as the refusal does, for a tie the cut just closed: nothing was refused, so nothing is traced. */
  private pulse(key: string): void {
    const knot = this.layer?.querySelector<HTMLElement>(`[data-key="${key}"]`);
    if (knot) knot.classList.add('refused');
  }

  /** A smoke that misses is refused with the asker's line, shown until the plan changes; any other refusal shakes. */
  protected refused(control: HTMLElement, outcome: Extract<Outcome, { kind: 'refused' }>): void {
    if (outcome.line === null) return super.refused(control, outcome);
    this.miss = outcome.line;
    this.draw('commit');
    const bind = this.layer?.querySelector<HTMLElement>('[data-key="commit"]');
    if (bind) refuse(bind);
  }
}
