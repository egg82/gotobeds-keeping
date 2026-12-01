// What the counter says about the day, drawn from the API's state view. Labels here are presentation of explicit
// fields (the slot id, the moon id); nothing is decided from text.
import type { CounterView, DayView, LedgerView, RecipeView, StateView, StockView } from '../api';

const SLOTS: Record<string, string> = { morning: 'Morning', afternoon: 'Afternoon', night: 'Night' };

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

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

/** Everything the counter screen draws. `supply` stays empty until the API carries a supply calendar. */
export interface Counter {
  saveId: number;
  /** The save's command count: the `after` of the next command. */
  commands: number;
  day: DayFacts;
  slot: SlotFacts;
  /** The beat at the counter, null when the slot's beats are all behind. */
  visit: CounterView | null;
  /** Open commissions, in the API's order. */
  ledger: LedgerView[];
  /** What the shop holds, in the API's order. */
  stock: StockView[];
  /** The recipes `make` accepts now; empty when nothing can be made. */
  recipes: RecipeView[];
  supply: SupplyDay[];
}

function capitalise(word: string): string {
  return word.charAt(0).toUpperCase() + word.slice(1);
}

export function counterFrom(state: StateView): Counter {
  return {
    saveId: state.save_id,
    commands: state.commands,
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
    visit: state.counter,
    ledger: state.ledger,
    stock: state.stock,
    recipes: state.recipes,
    supply: [],
  };
}

/** "Saturday 14 February": a day's weekday, date and month, never a year or a count of days. */
export function dayText(day: Pick<DayView, 'weekday' | 'day_of_month' | 'month'>): string {
  return `${capitalise(day.weekday)} ${day.day_of_month} ${MONTHS[day.month - 1] ?? ''}`.trim();
}

/** "Takes 1 hour": what a commitment costs, said on its card before the button that spends it. */
export function takesText(hours: number): string {
  return `Takes ${hours} ${hours === 1 ? 'hour' : 'hours'}`;
}

/** "4 hours left", or "Closed" for a slot the calendar closes (it has no hours). */
export function hoursText(slot: SlotFacts): string {
  if (slot.closed) return 'Closed';
  return `${slot.hoursLeft} ${slot.hoursLeft === 1 ? 'hour' : 'hours'} left`;
}
