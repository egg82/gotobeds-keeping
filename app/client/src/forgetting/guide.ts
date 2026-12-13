// Which taps the forgetting surface lets through. Each herb has its Light and Wet, each tie its Cut, one tap each, and
// tapping the same again takes it back; Start again clears the plan. While a guided First runs (the case's `guide`,
// from the API), only its current step's action acts (docs/decisions/teaching.md, "Minigames teach by trying, not by
// text"); the step a plan is on follows the server's `current_step` (gotobeds_app/minigames/forget/guide.py).
import type { ForgettingView, LineView } from '../api';
import type { Plan, Reading } from './reading';

export type Step = ForgettingView['guide'][number];

export type Action =
  | { kind: 'light'; herb: string }
  | { kind: 'wet'; herb: string }
  | { kind: 'cut'; tie: string }
  | { kind: 'clear' }
  | { kind: 'commit' };

export interface Hand {
  plan: Plan;
  reading: Reading;
  /** The guided step now current, or null (unguided, or the walk-through). */
  step: Step | null;
  guided: boolean;
  /** The forgetting is done: nothing acts but the way back. */
  locked: boolean;
  /** The memories the shopkeeper has to give (the listing's `blanks`): a plan burning more is never offered. */
  memories: number;
  /** What the asker said to the smoke that last missed, until the plan changes; null otherwise. */
  miss: LineView | null;
}

function shown(step: Step, plan: Plan): boolean {
  if (step.act === 'light') return plan.light === step.herb;
  if (step.act === 'wet') return plan.wet === step.herb;
  if (step.act === 'cut') return plan.cut === step.tie;
  return false;
}

/** The step `plan` is on: the first whose action it does not yet show (a commit is never shown). */
export function currentStep(guide: Step[], plan: Plan): Step | null {
  return guide.find((s) => !shown(s, plan)) ?? null;
}

function stepAllows(step: Step | null, action: Action): boolean {
  if (step === null) return false;
  if (action.kind === 'light' || action.kind === 'wet') return step.act === action.kind && step.herb === action.herb;
  if (action.kind === 'cut') return step.act === 'cut' && step.tie === action.tie;
  return action.kind === 'commit' && step.act === 'commit';
}

/** What the plan becomes after `action`: a light, wet or cut set, or taken back when it was already set. */
export function after(plan: Plan, action: Action): Plan {
  switch (action.kind) {
    case 'light': return { ...plan, light: plan.light === action.herb ? null : action.herb };
    case 'wet': return { ...plan, wet: plan.wet === action.herb ? null : action.herb };
    case 'cut': return { ...plan, cut: plan.cut === action.tie ? null : action.tie };
    case 'clear': return { light: null, wet: null, cut: null };
    case 'commit': return plan;
  }
}

/** The tie `action` ties again by cutting another: the one cut now, when `action` cuts a different tie; else null. */
export function retiedBy(plan: Plan, action: Action): string | null {
  return action.kind === 'cut' && plan.cut !== null && plan.cut !== action.tie ? plan.cut : null;
}

/** What the rules of the surface let through now: any sound tap unguided, only the step's own action guided. Moss is
 * damp already, so it is never wetted; lighting the bundle needs a plan that forgets, for no more memories than there
 * are to give (anything else the server refuses, so it is not offered). A smoke's bundle is bound once something is lit and is never greyed
 * for what it would do: a miss is the asker's to answer (docs/decisions/principles.md, "A refused seal at the counter is
 * the asker's to answer"). */
export function allows(table: ForgettingView, hand: Hand, action: Action): boolean {
  if (hand.locked) return false;
  const { plan } = hand;
  let sound = true;
  if (action.kind === 'wet') sound = table.herbs.find((h) => h.id === action.herb)?.kind !== 'moss';
  else if (action.kind === 'clear') sound = plan.light !== null || plan.wet !== null || plan.cut !== null;
  else if (action.kind === 'commit') sound = table.everyday ? plan.light !== null : hand.reading.status === 'forgotten' && hand.reading.burnt.length <= hand.memories;
  return sound && (hand.guided ? stepAllows(hand.step, action) : true);
}

/** The one control the guide is pointing at, which glows. */
export function isTarget(hand: Hand, action: Action): boolean {
  return hand.guided && !hand.locked && stepAllows(hand.step, action);
}
