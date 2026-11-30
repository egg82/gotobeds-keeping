// What the counter says about the day, drawn from the API's state view. Labels here are presentation of explicit
// fields (the slot id, the moon id); nothing is decided from text.
import type { StateView } from '../api';

const SLOTS: Record<string, string> = { morning: 'Morning', afternoon: 'Afternoon', night: 'Night' };

const MOONS: Record<string, string> = {
  new: 'New moon',
  waxing_crescent: 'Waxing crescent',
  first_quarter: 'First quarter',
  waxing_gibbous: 'Waxing gibbous',
  full: 'Full moon',
  waning_gibbous: 'Waning gibbous',
  last_quarter: 'Last quarter',
  waning_crescent: 'Waning crescent',
};

export interface DayFacts {
  weekday: string;
  /** The village's names for today, beside the weekday. */
  villageNames: string[];
  feast: string | null;
  /** Null where the calendar does not know the moon: nothing is drawn. */
  moon: string | null;
}

export interface SlotFacts {
  id: string;
  label: string;
  closed: boolean;
  hoursLeft: number;
}

/** One of the next days' supply facts. The API has no supply calendar yet, so none is ever built. */
export interface SupplyDay {
  weekday: string;
  items: string[];
}

export interface Visitor {
  id: string;
  name: string;
  /** The portrait's cut name under faces/. */
  face: string;
}

/** Everything the counter screen draws. `visitor` and `supply` are filled once the API carries them. */
export interface Counter {
  saveId: number;
  day: DayFacts;
  slot: SlotFacts;
  visitor: Visitor | null;
  supply: SupplyDay[];
}

function capitalise(word: string): string {
  return word.charAt(0).toUpperCase() + word.slice(1);
}

export function counterFrom(state: StateView): Counter {
  return {
    saveId: state.save_id,
    day: {
      weekday: capitalise(state.weekday),
      villageNames: state.village_names,
      feast: state.feast?.name ?? null,
      moon: state.moon === null ? null : (MOONS[state.moon] ?? null),
    },
    slot: {
      id: state.slot,
      label: SLOTS[state.slot] ?? capitalise(state.slot),
      closed: state.slot_closed,
      hoursLeft: state.hours_left,
    },
    visitor: null,
    supply: [],
  };
}

/** "4 hours left", or "Closed" for a slot the calendar closes (it has no hours). */
export function hoursText(slot: SlotFacts): string {
  if (slot.closed) return 'Closed';
  return `${slot.hoursLeft} ${slot.hoursLeft === 1 ? 'hour' : 'hours'} left`;
}
