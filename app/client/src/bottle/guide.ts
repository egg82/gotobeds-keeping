// Which taps the bottle surface lets through. Putting a layer in is one tap on an item; "Take out the top layer" takes
// the last one out and Start again all of them. While a guide runs (the case's `guide`, from the API), only its current
// step's action acts (docs/decisions/teaching.md, "Minigames teach by trying, not by text"). The step a plan is on
// follows the server's `current_step` (gotobeds_app/minigames/bottle/guide.py).
import type { BottleView, LineView } from '../api';
import type { Plan, Reading } from './reading';

export type Step = BottleView['guide'][number];

export type Action =
  | { kind: 'add'; item: string }
  | { kind: 'undo' }
  | { kind: 'clear' }
  | { kind: 'seal' };

export interface Hand {
  plan: Plan;
  reading: Reading;
  /** The most layers the bottle takes. */
  layers: number;
  /** How many layers at the bottom were laid before it opened: Take out and Start again leave them. */
  laid: number;
  /** The guided step now current, or null (unguided, or the walk-through). */
  step: Step | null;
  guided: boolean;
  /** What the asker said to the last seal that missed, until the plan changes; null otherwise. */
  miss: LineView | null;
  /** The calling back is done: nothing acts but the way back. */
  locked: boolean;
}

/** The step `plan` is on: the first layer it does not have at that height (past the `laid` ones, which the guide's steps
 * leave out), else the seal. */
export function currentStep(guide: Step[], plan: Plan, laid = 0): Step | null {
  return guide.find((s, i) => s.act !== 'add' || plan[laid + i] !== s.item) ?? null;
}

function stepAllows(step: Step | null, action: Action): boolean {
  if (step === null) return true;
  if (action.kind === 'add') return step.act === 'add' && step.item === action.item;
  return action.kind === 'seal' && step.act === 'seal';
}

/** What the rules of the surface let through now: any sound tap unguided, only the step's own action guided. */
export function allows(hand: Hand, action: Action): boolean {
  if (hand.locked) return false;
  const { plan } = hand;
  const sound = action.kind === 'add' ? !plan.includes(action.item) && plan.length < hand.layers : plan.length > hand.laid;
  return sound && (hand.guided ? stepAllows(hand.step, action) : true);
}

/** The one control the guide is pointing at, which glows. */
export function isTarget(hand: Hand, action: Action): boolean {
  return hand.guided && !hand.locked && hand.step !== null && stepAllows(hand.step, action);
}
