// Why a greyed back-room card can't be worked, in a line keyed on the server's refusal code.
import type { StateView } from '../api';

/** The line under a greyed Renew, keyed on the server's refusal code; none for a code with no line. */
export function renewWhy(refused: string | null): string | null {
  if (refused === 'not_night') return 'Rings are tied again at night.';
  if (refused === 'not_enough_hours') return 'Not enough of the night is left to tie it again.';
  if (refused === 'slot_closed') return 'Nothing more can be done tonight.';
  return null;
}

const UNTHREADING_COST = "Not tonight. Unthreading has already cost tomorrow morning's sleep.";

/** What a card greyed for want of hours says, by the working that took the night. */
const TOOK_THE_NIGHT: Record<NonNullable<StateView['night_taken_by']>, string> = {
  releasing: UNTHREADING_COST,
  forgetting: 'Not tonight. The forgetting has already taken the night.',
  calling_back: 'Not tonight. The calling back has already taken the night.',
  keeping: 'Not tonight. Tying a keeping has already taken the night.',
};

/** The line on a greyed back-room card, keyed on the server's refusal code and on what spent the morning (`already_asleep`)
 * or the night (`not_enough_hours`); none for a code with its own line elsewhere (`too_few_memories`). */
export function nightWhy(refused: string | null, spentBy: 'releasing' | 'stay_up' | null, took: StateView['night_taken_by']): string | null {
  if (refused === 'already_asleep' && spentBy !== null) {
    return spentBy === 'releasing' ? UNTHREADING_COST : "Not tonight. Staying up has already cost tomorrow morning's sleep.";
  }
  if (refused === 'not_enough_hours') return took === null ? "Not tonight. There isn't enough of the night left." : TOOK_THE_NIGHT[took];
  if (refused === 'slot_closed') return 'Nothing more can be done tonight.';
  return null;
}
