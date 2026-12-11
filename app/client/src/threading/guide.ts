// Which taps the threading surface lets through. Threading a charm is two taps, the charm and then an empty place. While
// a guided First runs (the case's `guide`, from the API), only its current step's action acts and the rest are drawn
// dimmed and inert (docs/decisions/teaching.md, "Minigames teach by trying, not by text"); the step a ring is on
// follows the server's `current_step` (gotobeds_app/minigames/ring/guide.py).
import type { LineView, ThreadingView } from '../api';
import type { Ring } from './reading';

export type Step = ThreadingView['guide'][number];

export type Action =
  | { kind: 'pick'; charm: string }
  | { kind: 'place'; at: number }
  | { kind: 'lift'; at: number }
  | { kind: 'clear' }
  | { kind: 'commit' };

export interface Hand {
  ring: Ring;
  /** The charm in hand, tapped and waiting for a place; null when none is. */
  picked: string | null;
  /** The guided step now current, or null (unguided, or the walk-through). */
  step: Step | null;
  guided: boolean;
  /** The ring as threaded reads a verdict the case ties off on (`holds`); a tie-off on any other is refused at no cost.
   * Always true for a knot: a full ring's Tie off is never greyed, and a miss is the asker's to answer. (Any ring
   * with an empty place is refused too: `allows` greys it first.) */
  holds: boolean;
  /** What the asker said to the knot that last missed, until the ring changes; null otherwise. */
  miss: LineView | null;
  /** The ring is tied: nothing acts but the way back. */
  locked: boolean;
}

/** The step `ring` is on: the first whose place it does not yet show (a commit is never shown). */
export function currentStep(guide: Step[], ring: Ring): Step | null {
  return guide.find((s) => !(s.act === 'place' && s.at !== null && ring[s.at] === s.charm)) ?? null;
}

function stepAllows(step: Step | null, hand: Hand, action: Action): boolean {
  if (step === null) return false;
  switch (action.kind) {
    case 'pick': return step.act === 'place' && step.charm === action.charm;
    case 'place': return step.act === 'place' && step.at === action.at && hand.picked === step.charm;
    case 'commit': return step.act === 'commit';
    default: return false;
  }
}

/** What the rules of the surface let through now: any sound tap unguided, only the step's own action guided. */
export function allows(hand: Hand, action: Action): boolean {
  const { ring } = hand;
  if (hand.locked) return false;
  const sound = action.kind === 'pick' ? !ring.includes(action.charm)
    : action.kind === 'place' ? hand.picked !== null && ring[action.at] === null
    : action.kind === 'lift' ? ring[action.at] !== null && ring[action.at] !== undefined
    : action.kind === 'clear' ? ring.some((c) => c !== null)
    : ring.every((c) => c !== null) && (hand.guided || hand.holds);
  return sound && (hand.guided ? stepAllows(hand.step, hand, action) : true);
}

/** The one control the guide is pointing at, which glows: the step's charm, then its place once the charm is in hand. */
export function isTarget(hand: Hand, action: Action): boolean {
  return hand.guided && !hand.locked && stepAllows(hand.step, hand, action) && !(action.kind === 'pick' && hand.picked === action.charm);
}
