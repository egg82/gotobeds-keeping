// What a working costs, as its price line says it before the player commits: the years in figures, what it does to the
// church door's water mark, and the years left once it is paid. Words present the API's fields; nothing is decided.
import type { CostsView, DayView, NightWorkView } from '../api';
import { dayText, takesFigure } from '../counter/facts';
import { change, figure, plural, type Figure, type Part } from '../counter/figure';

/** What a night's work does to the church door's next reading on `mark_on`, from the API's `sticks_mark`, so the Assessor's ladder is
 * seen coming; null when no reading comes. A releasing never sticks it, so its words say whether it still does. One that
 * turns the week's "will stay still" to a move (the API's `flips_mark`) says it moves after all. */
export function markText(sticks: boolean | null, releasing: boolean, on: DayView | null, flips: boolean): string | null {
  if (sticks === null || on === null) return null;
  const mark = `The church door's water mark will ${sticks ? 'stay still on' : 'move on'} ${dayText(on)}`;
  if (flips) return `${mark} after all`;
  if (releasing) return sticks ? `${mark} all the same` : mark;
  return sticks ? mark : `${mark} all the same`;
}

/** What the ring holds till once tied tonight, from the API's `holds_till`: the ring's date, whatever the ask named. */
export function holdsText(work: NightWorkView): string {
  return `Holds till ${dayText(work.holds_till)}`;
}

export function priced(parts: (Part | Part[] | null)[]): Part[] {
  return parts.flat().filter((p): p is Part => p !== null);
}

/** What a working costs in years: "−3 years". */
export function costFigure(years: number): Figure {
  return figure(`−${plural(years, 'year')}`, `Costs ${plural(years, 'year')}`);
}

/** Said on the price of a keeping, renewal or calling back when the API's `takes_last_years` says it brings the years
 * to the limit: the walk into the marsh is the ending that follows at dawn. */
export function lastYearsText(costs: CostsView): string | null {
  return costs.takes_last_years ? 'This working takes your last years. At dawn you walk into the marsh.' : null;
}

const FEW = ['', 'one more working', 'two more workings'];

/** Shown on the price of every other keeping, renewal or calling back: the years spent now and once it is paid, from the
 * API's `years_spent` and `years_after_next`, and, when the API sets `room_after_next` (only once few are left), how many
 * more fit before the one that takes the last years. */
export function yearsAfterParts(costs: CostsView): Part[] {
  if (costs.takes_last_years) return [];
  const spent = figure(change(costs.years_spent, costs.years_after_next),
    `Years spent: ${costs.years_spent}, then ${costs.years_after_next}`, 'Years spent');
  const room = costs.room_after_next;
  if (room === null) return [spent];
  if (room === 0) return [spent, 'The next working takes your last years.'];
  const more = FEW[room] ?? `${room} more workings`;
  return [spent, figure(plural(room, 'working') + ' to spare', `Room for ${more} before the one that takes your last years`)];
}

/** What a threading costs when its ring holds the side effect too, from the API's `side` price: the cost a year over the
 * clean one, the sentence saying why (naming `name`, the side subject), and the years spent and room at that price.
 * Null for a threading with no side effect. */
export function sidePriceOf(work: NightWorkView, costs: CostsView): ((name: string) => Part[]) | null {
  const side = work.side;
  if (side === null) return null;
  const at = { ...costs, takes_last_years: side.takes_last_years, years_after_next: side.years_after_next,
    room_after_next: side.room_after_next };
  return (name) => priced([takesFigure(work.hours), costFigure(side.years), `Holding ${name} too costs a year more.`,
    holdsText(work), markText(work.sticks_mark, false, work.mark_on, work.flips_mark), yearsAfterParts(at), lastYearsText(at)]);
}
