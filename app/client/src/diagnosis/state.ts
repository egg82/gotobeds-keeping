// The diagnosis work surface as a page state pushed over the counter: it takes the surface alone
// (docs/decisions/teaching.md, "Minigames teach by trying, not by text"). The page pencils marks and shows the live
// reading; only a commit goes to the server, and what the server answers is read at the counter. The pencilled plan is
// kept in the save's place until the commit.
import './diagnosis.css';
import './grid-fit.css';
import '../counter/counter.css';
import { postCommand, type CaseView, type CounterView, type Outcome, type Screen } from '../api';
import { refuse } from '../counter/dom';
import { sayFailed } from '../counter/failed';
import { applyScale, scaleFor } from '../counter/scale';
import type { Hearing, PageState, StateStack } from '../shell/stack';
import type { Ui } from './draw/control';
import { drawSurface } from './draw/surface';
import { currentStep, type Action, type Script } from './guide/engine';
import { complete, EMPTY_PLAN, pencil, pickCondition, pickRemedy, readingOf, type Plan } from './reading';
import { traceStep } from '../telemetry';

/** What the counter needs to carry on after the work: the server's answer to the commit (played or stale), or null when
 * the player left without committing. */
export type Done = (outcome: Outcome | null) => void;

export interface Work {
  saveId: number;
  /** The save's command count: the `after` of the commit. */
  commands: number;
  visit: CounterView;
  table: CaseView;
  /** The guide to follow, or null for an unguided puzzle. */
  script: Script | null;
}

export class DiagnosisState implements PageState {
  trace() { return { screen: 'diagnosis', case: this.work.table.id }; }
  readonly covers = true;
  hearing(): Partial<Hearing> {
    return { place: 'shop' };
  }
  private layer: HTMLElement | undefined;
  private observer: ResizeObserver | undefined;
  private onKey: ((e: KeyboardEvent) => void) | undefined;
  private plan: Plan;
  /** A committed puzzle waiting on its walk-through: the server's answer, held until the player goes back. */
  private held: Outcome | null = null;
  private sending = false;
  /** The player went back while the serve was out: its answer goes straight to the counter. */
  private left = false;
  /** The remedy the last commit fizzled on, said under the controls until the plan changes. */
  private fizzled: Ui['fizzled'] = null;

  /** `pencilled`: the plan as a reload found it; each mark, condition and remedy is kept while it is still this case's.
   * `walked`: the reload found its serve played and the walk-through open, with no answer to hand back. */
  constructor(private readonly stack: StateStack, private readonly work: Work, private readonly onDone: Done, pencilled: Plan = EMPTY_PLAN,
    private readonly walked = false) {
    this.plan = keptPlan(work.table, pencilled);
  }

  /** The serve is sent, or was when a reload found the walk-through open: the plan no longer changes. */
  private get locked(): boolean {
    return this.held !== null || this.walked;
  }

  /** The plan, and once the serve is played its walk-through, which a reload opens again; nothing for a serve that went
   * stale, whose answer the counter takes. */
  keep(): Screen | null {
    const walked = this.walked || this.held?.kind === 'played';
    if (this.held !== null && !walked) return null;
    const { marks, condition, remedy } = this.plan;
    return { screen: 'diagnosis', visit: this.work.visit.beat, marks: { ...marks }, condition, remedy, walked };
  }

  enter(layer: HTMLElement): void {
    this.layer = layer;
    layer.classList.add('diagnosis-layer');
    this.observer = new ResizeObserver(() => applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight)));
    this.observer.observe(layer);
    applyScale(layer, scaleFor(layer.clientWidth, layer.clientHeight));
    this.onKey = (e) => { if (e.key === 'Escape' && !this.guided && !this.locked) this.leave(); };
    layer.ownerDocument.addEventListener('keydown', this.onKey);
    this.draw('');
  }

  exit(): void {
    this.observer?.disconnect();
    if (this.onKey !== undefined) this.layer?.ownerDocument.removeEventListener('keydown', this.onKey);
  }

  private get guided(): boolean {
    return this.work.script !== null;
  }

  private ui(): Ui {
    const { table, script } = this.work;
    const step = script === null || this.locked ? null : currentStep(script, this.plan);
    return {
      table, plan: this.plan, reading: readingOf(table, this.plan.marks), step, guided: this.guided, locked: this.locked,
      fizzled: this.fizzled, act: (action, control) => this.act(action, control),
    };
  }

  /** Draws the surface whole from the plan, and puts focus back on the control it was on (else the glowing one). */
  private draw(focusKey: string): void {
    const layer = this.layer;
    if (layer === undefined) return;
    const leave = { back: () => this.leave(), done: () => this.finish() };
    const surface = drawSurface(layer.ownerDocument, this.ui(), this.work.visit, this.work.script, this.locked, leave);
    layer.replaceChildren(surface);
    const again = focusKey === '' ? null : surface.querySelector<HTMLElement>(`[data-key="${focusKey}"]`);
    (again ?? surface.querySelector<HTMLElement>('.target') ?? surface.querySelector<HTMLElement>('button'))?.focus();
    this.stack.kept();
  }

  private act(action: Action, control: HTMLElement): void {
    if (this.sending) return;
    if (action.kind === 'commit') {
      void this.commit(control);
      return;
    }
    if (action.kind === 'mark') this.plan = pencil(this.plan, action.feature, action.mark);
    else if (action.kind === 'condition') this.plan = pickCondition(this.plan, action.id);
    else this.plan = pickRemedy(this.plan, action.id);
    this.fizzled = null;
    traceStep(control, false);
    this.draw(control.dataset['key'] ?? '');
  }

  private async commit(control: HTMLElement): Promise<void> {
    const { condition, remedy } = this.plan;
    if (!complete(this.plan) || condition === null || remedy === null) return;
    this.sending = true;
    const { saveId, commands, visit } = this.work;
    const outcome = await postCommand(saveId, commands, 'serve', { visit: visit.beat, condition, remedy });
    this.sending = false;
    if (this.left) return this.onDone(outcome);
    if (outcome.kind === 'failed') {
      if (this.layer !== undefined) sayFailed(this.layer);
    } else if (outcome.kind === 'refused' && outcome.code === 'fizzled') {
      this.fizzled = remedy;
      this.draw('commit');
      const again = this.layer?.querySelector<HTMLElement>('[data-key="commit"]');
      if (again) refuse(again); // the plan stays for another try, with the line saying why under it
    } else if (outcome.kind === 'refused' || outcome.kind === 'down') {
      refuse(control); // a shop that cannot be reached, or another refusal: the commit shakes, and the plan stays
    } else if (outcome.kind === 'played' && this.work.script !== null) {
      this.held = outcome;
      this.draw('');
    } else {
      this.held = outcome;
      this.finish();
    }
  }

  /** Back to the counter without committing: the pencilled plan is dropped. */
  private leave(): void {
    this.left = true;
    this.stack.remove(this);
    this.onDone(null);
  }

  /** Back to the counter, handing it what the server answered; after a walk-through a reload opened, nothing, since the
   * counter was drawn from the save after the serve. */
  private finish(): void {
    const outcome = this.held;
    if (outcome === null && !this.walked) return;
    this.stack.remove(this);
    this.onDone(outcome);
  }
}

function keptPlan(table: CaseView, plan: Plan): Plan {
  const marks = Object.fromEntries(Object.entries(plan.marks).filter(([id]) => table.features.some((f) => f.id === id)));
  const condition = table.conditions.some((c) => c.id === plan.condition) ? plan.condition : null;
  const remedy = table.remedies.some((r) => r.id === plan.remedy) ? plan.remedy : null;
  return { marks, condition, remedy };
}
