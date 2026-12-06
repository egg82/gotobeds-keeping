// Which taps the releasing surface lets through. Pencilling a charm off is one tap on it; Undo puts the last one back
// and Start again all of them. While a guided First runs (the case's `guide`, from the API), only its current step's
// action acts (docs/decisions/teaching.md, "Minigames teach by trying, not by text"); the step a plan is on follows the
// server's `current_step` (gotobeds_app/minigames/ring/unthread/guide.py).
import type { UnthreadingView } from '../api';
import type { Plan, Reading } from './reading';

export type Step = UnthreadingView['guide'][number];

export type Action =
  | { kind: 'take'; charm: string }
  | { kind: 'undo' }
  | { kind: 'clear' }
  | { kind: 'commit' };

export interface Hand {
  plan: Plan;
  reading: Reading;
  /** The most charms that can come off. */
  hours: number;
  /** The charms in play: neither gone nor another visit's. */
  live: readonly string[];
  /** The guided step now current, or null (unguided, or the walk-through). */
  step: Step | null;
  guided: boolean;
  /** The releasing is done: nothing acts but the way back. */
  locked: boolean;
}

/** The step `plan` is on: the first take it has not made at that point in its order, else the commit. */
export function currentStep(guide: Step[], plan: Plan): Step | null {
  return guide.find((s, i) => s.act !== 'take' || plan[i] !== s.charm) ?? null;
}

function stepAllows(step: Step | null, action: Action): boolean {
  if (step === null) return false;
  if (action.kind === 'take') return step.act === 'take' && step.charm === action.charm;
  return action.kind === 'commit' && step.act === 'commit';
}

/** What the rules of the surface let through now: any sound tap unguided, only the step's own action guided. */
export function allows(hand: Hand, action: Action): boolean {
  if (hand.locked) return false;
  const { plan } = hand;
  const sound = action.kind === 'take'
    ? hand.live.includes(action.charm) && !plan.includes(action.charm) && hand.reading.status === 'open' && plan.length < hand.hours
    : plan.length > 0 && (action.kind !== 'commit' || hand.guided || hand.reading.status === 'released');
  return sound && (hand.guided ? stepAllows(hand.step, action) : true);
}

/** The one control the guide is pointing at, which glows. */
export function isTarget(hand: Hand, action: Action): boolean {
  return hand.guided && !hand.locked && stepAllows(hand.step, action);
}
