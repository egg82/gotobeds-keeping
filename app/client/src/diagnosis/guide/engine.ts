// The guided first puzzle's mechanism. A script is data (its own file per case, keyed on piece ids): an ordered list of
// steps, each naming the one action that advances it, the pieces its text is about, and a few words saying why. The
// surface allows only the current step's action; everything else is drawn and inert (docs/decisions/teaching.md,
// "Minigames teach by trying, not by text").
import type { Mark, Plan } from '../reading';

export type PieceKind = 'feature' | 'condition' | 'remedy';

/** A piece of the case, named the way a request's `points_at` names it. */
export interface Piece {
  kind: PieceKind;
  id: string;
}

export type Action =
  | { kind: 'mark'; feature: string; mark: Mark }
  | { kind: 'condition'; id: string }
  | { kind: 'remedy'; id: string }
  | { kind: 'commit' };

export interface Step {
  /** The only action the surface allows while this step is current. */
  act: Action;
  /** The pieces this step is about: they light on the table, and so does every request phrase that points at one. */
  lights: Piece[];
  /** One short line saying what to do: the glowing control, named by its effect. */
  do: string;
  /** One short line saying why it is needed, from what the request said. */
  why: string;
}

export interface Script {
  steps: Step[];
  /** The one line the surface ends on once the puzzle is committed: this one is done. */
  done: string;
}

export function pieceKey(piece: Piece): string {
  return `${piece.kind}:${piece.id}`;
}

export function sameAction(a: Action, b: Action): boolean {
  if (a.kind !== b.kind) return false;
  switch (a.kind) {
    case 'mark': return b.kind === 'mark' && a.feature === b.feature && a.mark === b.mark;
    case 'condition': return b.kind === 'condition' && a.id === b.id;
    case 'remedy': return b.kind === 'remedy' && a.id === b.id;
    case 'commit': return true;
  }
}

/** True when the plan already shows what the action does. Commit is never done by the plan: it ends the work. */
function done(act: Action, plan: Plan): boolean {
  switch (act.kind) {
    case 'mark': return plan.marks[act.feature] === act.mark;
    case 'condition': return plan.condition === act.id;
    case 'remedy': return plan.remedy === act.id;
    case 'commit': return false;
  }
}

/** The step the plan is on: the first one whose action it does not yet show. Null when the script is finished. */
export function currentStep(script: Script, plan: Plan): Step | null {
  return script.steps.find((step) => !done(step.act, plan)) ?? null;
}

/** True when `points` (a span's `points_at`) names a piece the step lights. */
export function lights(step: Step | null, points: readonly Piece[]): boolean {
  if (step === null) return false;
  const lit = new Set(step.lights.map(pieceKey));
  return points.some((p) => lit.has(pieceKey(p)));
}
