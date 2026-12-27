// What the counter says about the day, drawn from the API's state view. Labels here are presentation of explicit
// fields (the slot id, the moon id); nothing is decided from text.
import type {
  AssessorView, ChalkView, CounterView, DayView, IntroductionsView, LapsedNoteView, LedgerView, LineView, OfferedWaitView, OpeningView, RecipeView, RingView, ShelfView, SourcingView, StateView, StockView,
  WantView, WeekDayView, YouView,
} from '../api';
import type { Blanks } from './make/labels';
import { figure, plural, type Figure } from './figure';
import { lineText } from './room/assessor';
import type { Dressing } from './room/dressing';

/** The slot a save opens on, for a page drawn before there is a counter (the opening). */
export const FIRST_SLOT_LABEL = 'Morning';
const SLOTS: Record<string, string> = { morning: FIRST_SLOT_LABEL, afternoon: 'Afternoon', night: 'Night' };
const SLOT_PHRASES: Record<string, string> = { morning: 'this morning', afternoon: 'this afternoon', night: 'tonight' };

/** How a sentence names the slot it is in, from the slot's id: "this morning", "this afternoon", "tonight". */
export const slotPhrase = (slot: string): string => SLOT_PHRASES[slot] ?? `this ${slot}`;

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
  /** The save's day number: the key the calendar orders and matches days by. */
  number: number;
  weekday: string;
  /** "2 February". */
  date: string;
  /** The village's names for today, beside the weekday. */
  villageNames: string[];
  feast: string | null;
  /** Null where the calendar does not know the moon: nothing is drawn. */
  moon: string | null;
  /** The calendar's season id ("winter", "thaw", "green", "harvest"); null when it names none. */
  season: string | null;
  /** The calendar's weather id ("fog", "rain", "snow"); null for an ordinary day. */
  weather: string | null;
}

export interface SlotFacts {
  id: string;
  label: string;
  closed: boolean;
  hoursLeft: number;
  /** How far the sleep spent shows (the API's `sleep_band`): the shop looks later at every hour, the scene clock never moves. */
  sleepBand: number;
}

/** Everything the counter screen draws. */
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
  /** The promises that lapsed whose note is still up, in the API's order. */
  lapsed: LapsedNoteView[];
  /** The wants on the ledger, in the API's order: never owed, each turned down from its note. */
  wants: WantView[];
  /** The rings on the back-room wall, in the API's order: what a wait names when one gives way on the way. */
  wall: RingView[];
  /** What the shop holds, in the API's order. */
  stock: StockView[];
  /** The recipes `make` accepts now, and those it would but for the hours (`refused`); empty when there are none. */
  recipes: RecipeView[];
  /** The afternoon's ways of bringing stock in that come today, each saying whether `source` accepts it now; empty
   * outside the afternoon. */
  sourcing: SourcingView[];
  /** The row of labels at the back of the counter: memories spent, each a blank label until it is relearned, and the
   * label kept back once an ending's scene keeps one. */
  blanks: Blanks;
  /** The player, and what a name may be. */
  you: YouView;
  /** The opening, while the save waits for the player to sign the ledger; null after. */
  opening: OpeningView | null;
  /** The wait the settled counter offers, with its preview: work is open but blocked on an arrival; null otherwise. */
  offeredWait: OfferedWaitView | null;
  /** The slot holds nothing more: the slip closes on `closing` and its "Go on" ends the slot. */
  slotDone: boolean;
  /** Where End lands when that is beyond the next slot ("night", "Fri 27 Mar", "Sat 28 Mar, afternoon"), as the API says
   * (`end_lands`); null when it lands on the next slot, and the control says no more than "End morning". */
  endLands: string | null;
  /** The week strip: the seven days from today, today first, each played or passing as the End control plays out. */
  week: WeekDayView[];
  /** The line under the strip: the next cart and its goods, or today's cart; null when none comes in the days shown. */
  week_cart: string | null;
  /** The plaque's line that sees the last day for work coming (the API's `week_coming`); null outside its weeks. */
  week_coming: string | null;
  /** The vignette a done front-room slot closes on; null when the slot is not done, or at night. */
  closing: LineView | null;
  /** An ending is fixed (the API's `ending_fixed`): nothing can be sourced, whatever the slot. Play may still be going. */
  endingFixed: boolean;
  /** The ending's card once play is over (the API's `end_card`): its name and a line in the past tense. Every command is
   * refused then, so End is inert and Menu is the way out. Null before. */
  endCard: StateView['end_card'];
  /** The front room's arranging shelves, as each is found. */
  shelves: ShelfView[];
  /** The water mark chalked on the church door, seen through the window; null when the calendar has no water. */
  chalk: ChalkView | null;
  /** The piece standing in each of the room's places, by place id (null: nothing), as the server keys it on the story. */
  dressing: Dressing;
  /** The causeway posts the window shows a still figure at, counted from the shop outward; empty when it shows none. */
  figures: number[];
  /** Cobb, who reads that door each Thursday, and what his visits do; null when nobody comes. */
  assessor: AssessorView | null;
  /** The step the shop shows now and the bar's controls still greyed, as the API decides (intro/intro.ts draws them). */
  introductions: IntroductionsView;
}

/** A save with no name and no commands yet: the first thing it needs is the player's name. */
export function needsName(counter: Counter): boolean {
  return counter.commands === 0 && counter.you.name === null;
}

export function capitalise(word: string): string {
  return word.charAt(0).toUpperCase() + word.slice(1);
}

/** What follows a date in a later game year: " next year", else nothing. Every shown date takes its words from here, so
 * `years_ahead` is required wherever a date is written (today's own date passes 0). */
export function laterYear(day: Pick<DayView, 'years_ahead'>): string {
  const n = day.years_ahead;
  return n === 1 ? ' next year' : n > 1 ? ` in ${n} years` : '';
}

/** A day's facts from the API's fields for it, which a state and a calendar day name alike. */
export function dayFactsOf(day: Pick<DayView, 'day' | 'weekday' | 'day_of_month' | 'month' | 'years_ahead' | 'village_names' | 'feast' | 'moon' | 'season' | 'weather'>): DayFacts {
  return {
    number: day.day,
    weekday: capitalise(day.weekday),
    date: `${day.day_of_month} ${MONTHS[day.month - 1] ?? ''}${laterYear(day)}`.trim(),
    villageNames: day.village_names,
    feast: day.feast?.name ?? null,
    moon: day.moon === null ? null : (MOONS[day.moon] ?? null),
    season: day.season,
    weather: day.weather,
  };
}

export function counterFrom(state: StateView): Counter {
  return {
    saveId: state.save_id,
    commands: state.commands,
    day: dayFactsOf({ ...state, years_ahead: 0 }),
    slot: {
      id: state.slot,
      label: SLOTS[state.slot] ?? capitalise(state.slot),
      closed: state.slot_closed,
      hoursLeft: state.hours_left,
      sleepBand: state.costs.sleep_band,
    },
    visit: state.counter,
    ledger: state.ledger,
    lapsed: state.lapsed,
    wants: state.wants,
    wall: state.wall,
    stock: state.stock,
    recipes: state.recipes,
    sourcing: state.sourcing,
    blanks: { spent: state.costs.memories_spent, kept: state.costs.kept_label, forgotEbba: state.costs.forgot_ebba,
      line: state.costs.blank_line === null ? null : lineText(state.costs.blank_line) },
    you: state.you,
    opening: state.opening,
    offeredWait: state.offered_wait,
    slotDone: state.slot_done,
    endLands: endLandsText(state),
    week: state.week,
    week_cart: state.week_cart,
    week_coming: state.week_coming,
    closing: state.closing,
    endingFixed: state.ending_fixed,
    endCard: state.end_card,
    shelves: state.shelves,
    chalk: state.chalk,
    dressing: state.dressing,
    figures: state.figures,
    assessor: state.assessor,
    introductions: state.introductions,
  };
}

/** "Saturday 14 February": a day's weekday, date and month, then "next year" when it falls in a later game year. */
export function dayText(day: Pick<DayView, 'weekday' | 'day_of_month' | 'month' | 'years_ahead'>): string {
  return `${capitalise(day.weekday)} ${day.day_of_month} ${MONTHS[day.month - 1] ?? ''}${laterYear(day)}`.trim();
}

/** Where a wait lands, from its `arrives` and `slot`: "this afternoon", the slot's own label, when it lands later today;
 * else the day. */
export function landsText(arrives: Pick<DayView, 'day' | 'weekday' | 'day_of_month' | 'month' | 'years_ahead'>, slot: string, today: number): string {
  return arrives.day === today ? slotPhrase(slot) : dayText(arrives);
}

/** The day's number in its month, for a cell that names the weekday beside it. */
export function dayNumber(day: Pick<DayView, 'day_of_month'>): string {
  return String(day.day_of_month);
}

/** "Friday night", by the calendar's own weekday. */
export function nightText(day: Pick<DayView, 'weekday'>): string {
  return `${capitalise(day.weekday)} night`;
}

/** "Lapsed · can still be called back until Friday night": a lapsed working, and the last night it can still be done. */
export function lapsedNightText(day: Pick<DayView, 'weekday'>): string {
  return `Lapsed · can still be called back until ${nightText(day)}`;
}

/** "Tue 10 Mar": `dayText` short, for a line that must fit the plaque. */
export function shortDayText(day: Pick<DayView, 'weekday' | 'day_of_month' | 'month' | 'years_ahead'>): string {
  return `${capitalise(day.weekday).slice(0, 3)} ${day.day_of_month} ${(MONTHS[day.month - 1] ?? '').slice(0, 3)}${laterYear(day)}`.trim();
}

/** Where End would land, named only when it passes more than the next slot: the slot alone within today, else the day
 * (`shortDayText`) with the slot unless it is the morning. */
function endLandsText(state: StateView): string | null {
  const { slot, day, past_next: past } = state.end_lands;
  if (!past) return null;
  if (day.day === state.day) return slot;
  return slot === 'morning' ? shortDayText(day) : `${shortDayText(day)}, ${slot}`;
}

/** The End label's `lands` fill, present only when End passes more than the next slot. */
export function landingFill(counter: Counter | null): { lands?: string } {
  return counter?.endLands == null ? {} : { lands: counter.endLands };
}

/** "Takes 2 h": what a commitment costs, shown on its card before the button that spends it. */
export function takesFigure(hours: number): Figure {
  return figure(`${hours} h`, `Takes ${plural(hours, 'hour')}`, 'Takes');
}

/** "4 h left": the hours the slot has, or null for a slot the calendar closes (it has none). */
export function hoursFigure(slot: SlotFacts): Figure | null {
  return slot.closed ? null : figure(`${slot.hoursLeft} h left`, `${plural(slot.hoursLeft, 'hour')} left`);
}

/** Why the hours refuse a commitment, as the API's code says it (`serve_refused`, a recipe's `refused`). */
export type HoursRefusal = 'not_enough_hours' | 'slot_closed';

/** What a commitment of `hours` costs and, when the API says the hours refuse it, what the slot has left: "Takes 2 h",
 * then "1 h left". */
export function costFigures(hours: number, refused: HoursRefusal | null, slot: SlotFacts | null): Figure[] {
  const left = refused === null || slot === null ? null : hoursFigure(slot);
  return left === null ? [takesFigure(hours)] : [takesFigure(hours), left];
}

/** Why a make is refused for the hours or the stock, as the API's recipe `refused` says it. */
export type MakeRefusal = HoursRefusal | 'not_in_stock';

/** A stood-down control's accessible name: what it is, what it takes and why the hours refuse it (`slot`, the slot's id:
 * "the shop is shut tonight"), then what the stock lacks (`short`, "angelica and comfrey") when it lacks anything. */
export function refusedName(label: string, hours: number, refused: MakeRefusal, slot: string, short = ''): string {
  const hoursWhy = refused === 'slot_closed' ? `, the shop is shut ${slotPhrase(slot)}` : refused === 'not_enough_hours' ? ', more than are left' : '';
  return `${label}: takes ${plural(hours, 'hour')}${hoursWhy}${short === '' ? '' : `, needs ${short}`}`;
}
