// The threading surface as a page state pushed over the back room, or for a daylight knot (the table's `everyday`)
// straight over the counter: it takes the screen alone (docs/decisions/teaching.md, "Minigames teach by trying, not by
// text"). Charms are threaded in pencil for free and read live; only tying off goes to the server, as the `thread`
// command (`daylight` for a knot), and what it costs is shown beside the control before it is tapped.
import type { LineView, Outcome, Screen, ThreadingView } from '../api';
import type { Room } from '../actions/working';
import type { Part } from '../counter/figure';
import type { Hearing } from '../shell/stack';
import { WorkingState, type Done, type Leave } from '../backroom/working';
import type { StateStack } from '../shell/stack';
import { uiOf, type Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Hand } from './guide';
import { emptyRing, readingOf, type Ring } from './reading';
import { refuse } from '../counter/dom';
import { traceStep } from '../telemetry';

/** What tying off sends: a commission's owed threading, or the counter visitor's knot. */
export type Tie = { kind: 'thread' | 'daylight'; visit: string };

/** The night's work as the surface names it. */
export interface Job {
  tie: Tie;
  threading: string;
  title: string;
  who: string;
  due: string;
  /** What tying off costs, from the API's night work: shown before the commit, and exactly what it takes. */
  price: Part[];
  /** What tying off costs when the ring holds the side effect too, given the side subject's name; null with none. */
  sidePrice: ((name: string) => Part[]) | null;
  /** The first case of its working the save has met: its guided First plays. */
  first: boolean;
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
  hearing(): Partial<Hearing> {
    return { place: this.work.table.everyday ? 'shop' : 'back' };
  }
  private ring: Ring;
  private picked: string | null = null;
  /** What the asker said to the knot that last missed: gone once the ring changes. */
  private miss: LineView | null = null;

  /** `pencilled`: the cord and the charm in hand as a reload found them, each kept while it still fits this case. */
  constructor(stack: StateStack, private readonly work: Work, onDone: Done, pencilled?: { ring: readonly (string | null)[]; picked: string | null }, walked = false) {
    super(stack, onDone, walked);
    this.ring = fits(work.table, pencilled?.ring) ? pencilled.ring : emptyRing(work.table);
    this.picked = work.table.charms.some((c) => c.id === pencilled?.picked) ? pencilled?.picked ?? null : null;
  }

  protected plan(walked: boolean): Screen {
    return { screen: 'threading', visit: this.work.job.tie.visit, ring: [...this.ring], picked: this.picked, walked };
  }

  private get guided(): boolean {
    return this.work.job.first && this.work.table.guide.length > 0;
  }

  protected get firstRuns(): boolean {
    return this.guided;
  }

  protected get walks(): boolean {
    return this.guided && this.work.table.done !== '';
  }

  private ui(): Ui {
    const { table } = this.work;
    const { locked } = this;
    const reading = readingOf(table, this.ring);
    const hand: Hand = { ring: this.ring, picked: this.picked, guided: this.guided, locked, miss: this.miss,
      holds: table.everyday || table.holds.includes(reading.verdict), step: this.guided && !locked ? currentStep(table.guide, this.ring) : null };
    return uiOf(table, hand, reading, (action, control) => this.act(action, control));
  }

  private get room(): Room {
    return this.work.table.everyday ? 'counter' : 'back room';
  }

  protected surface(doc: Document, walking: boolean, leave: Leave): HTMLElement {
    return drawSurface(doc, this.ui(), this.work.job, walking, leave, this.room);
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
    this.miss = null;
    traceStep(control, action.kind === 'lift' || action.kind === 'clear');
    this.draw(control.dataset['key'] ?? '');
  }

  /** A knot that misses is refused with the asker's line, shown until the ring changes; any other refusal shakes. */
  protected refused(control: HTMLElement, outcome: Extract<Outcome, { kind: 'refused' }>): void {
    if (outcome.line === null) return super.refused(control, outcome);
    this.miss = outcome.line;
    this.draw('commit');
    const tie = this.layer?.querySelector<HTMLElement>('[data-key="commit"]');
    if (tie) refuse(tie);
  }

  /** Ties off a full ring: a ring that does not hold, or a shop that cannot be reached, shakes the control and stays. */
  private tie(control: HTMLElement): void {
    const charms = this.ring.filter((c): c is string => c !== null);
    if (charms.length !== this.ring.length) return;
    const { job } = this.work;
    if (job.tie.kind === 'daylight') void this.commit(control, this.work, 'daylight', { visit: job.tie.visit, plan: charms });
    else void this.commit(control, this.work, 'thread', { visit: job.tie.visit, charms });
  }
}

function fits(table: ThreadingView, ring: readonly (string | null)[] | undefined): ring is Ring {
  const placed = (ring ?? []).filter((c): c is string => c !== null);
  return ring?.length === table.places && new Set(placed).size === placed.length
    && placed.every((c) => table.charms.some((t) => t.id === c));
}
