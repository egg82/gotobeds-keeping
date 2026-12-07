// What the back room says, drawn from the API's fields: each ring on the wall, each piece of the night's work, and what
// the workings have cost. Words here present explicit fields (`is_due`, `renewal`, `years`, a day's feast); nothing is
// decided.
import type { CallWorkView, ForgetWorkView, LedgerView, NightWorkView, ReleaseWorkView, RingView, StateView, StayUpView, CostsView } from '../api';
import { dayText, laterYear, takesFigure, untilNightText } from '../counter/facts';
import { change, figure, plural, type Figure, type Part } from '../counter/figure';
import type { Tie } from '../threading/state';
import type { Job as CallJob } from '../bottle/state';
import type { Job as ForgetJob } from '../forgetting/state';
import type { Job as ReleaseJob } from '../unthreading/state';
import { laterText } from '../unthreading/words';

/** Renewing a slack ring, as its frame offers it: the tap opens the ring's screen, whose "Tie it again" sends `renew`, with no
 * threading to play. */
export interface RenewFacts {
  ring: string;
  title: string;
  who: string;
  /** "Gives way after Saturday 3 October": the ring's last day, from the API. */
  due: string;
  /** What renewing it costs, shown on the control before it is tapped: the night's hours and the years. */
  price: Part[];
  workable: boolean;
  /** Why `renew` would be refused now, the server's code; null while workable. */
  refused: string | null;
  /** The shop's line under the ring on its screen, from the API. */
  line: string;
}

export interface RingFacts {
  ring: string;
  name: string;
  /** From its due day the ring sags and asks to be renewed; before it, it hangs tight. */
  slack: boolean;
  state: string;
  /** The face drawn inside the ring, or null to leave the ring empty. */
  face: string | null;
  who: string;
  /** The renewal its frame offers while it hangs slack; null while it is tight. */
  renew: RenewFacts | null;
}

/** A day as the wall names it: its feast when it has one ("Michaelmas"), else its date. */
function dayName(day: NonNullable<RingView['due']>): string {
  return day.feast === null ? dayText(day) : `${day.feast.name}${laterYear(day)}`;
}

/** What a night's work does to the church door's next reading, from the API's `sticks_mark`, so the Assessor's ladder is
 * seen coming; null when no reading comes. A releasing never sticks it, so its words say whether it still does. */
export function markText(sticks: boolean | null, releasing: boolean): string | null {
  if (sticks === null) return null;
  if (releasing) return sticks ? "The church door's water mark will stay still on Saturday all the same" : "The church door's water mark will move on Saturday";
  return sticks ? "The church door's water mark will stay still on Saturday" : "The church door's water mark will move on Saturday all the same";
}

function priced(parts: (Part | Part[] | null)[]): Part[] {
  return parts.flat().filter((p): p is Part => p !== null);
}

/** What a working costs in years: "−3 years". */
function costFigure(years: number): Figure {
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

function renewFacts(ring: RingView, costs: CostsView): RenewFacts | null {
  const renewal = ring.renewal;
  if (renewal === null || ring.holds_through === null) return null;
  return {
    ring: ring.ring,
    title: ring.name,
    who: ring.asked_by.name,
    due: `Gives way after ${dayText(ring.holds_through)}`,
    price: priced([takesFigure(renewal.hours), costFigure(renewal.years), markText(renewal.sticks_mark, false),
      yearsAfterParts(costs), lastYearsText(costs)]),
    workable: renewal.workable,
    refused: renewal.refused,
    line: renewal.line,
  };
}

/** The line under a greyed Renew, keyed on the server's refusal code; none for a code with no line. */
export function renewWhy(refused: string | null): string | null {
  if (refused === 'not_night') return 'Rings are tied again at night.';
  if (refused === 'not_enough_hours') return 'Not enough of the night is left to tie it again.';
  if (refused === 'slot_closed') return 'Nothing more can be done tonight.';
  return null;
}

/** What the wall says of a ring: its slack days, its due day, or, for a calling back, that it has no due date. */
function ringState(ring: RingView): string {
  if (ring.due === null || ring.holds_through === null) return 'no due date';
  return ring.is_due ? `slack till ${dayName(ring.holds_through)}` : `tight till ${dayName(ring.due)}`;
}

/** A ring as the wall draws it; with no `costs` it offers no renewal, for a ring shown read-only. */
export function ringFacts(ring: RingView, costs: CostsView | null): RingFacts {
  return {
    ring: ring.ring,
    name: ring.name,
    slack: ring.is_due,
    state: ringState(ring),
    face: ring.kept?.portrait ?? null,
    who: ring.asked_by.name,
    renew: costs === null ? null : renewFacts(ring, costs),
  };
}

export interface WorkFacts {
  visit: string;
  tie: Tie;
  threading: string;
  title: string;
  who: string;
  due: string;
  /** What tying it off costs, said before the player commits: the night's hours and the years. */
  price: Part[];
  years: number;
  workable: boolean;
}

export function workFacts(work: NightWorkView, wall: RingView[], ledger: LedgerView[], costs: CostsView): WorkFacts {
  return {
    visit: work.visit,
    tie: { kind: 'thread', visit: work.visit },
    threading: work.threading,
    title: wall.find((r) => r.ring === work.ring)?.name ?? 'A keeping',
    who: ledger.find((e) => e.visit === work.visit)?.villager.name ?? '',
    due: `By ${dayText(work.due)}`,
    price: priced([takesFigure(work.hours), costFigure(work.years), markText(work.sticks_mark, false),
      yearsAfterParts(costs), lastYearsText(costs)]),
    years: work.years,
    workable: work.workable,
  };
}

/** A commission's owed releasing, as its slip offers it and the releasing surface names it. */
export interface ReleaseFacts extends ReleaseJob {
  kind: 'release';
  /** The wall ring it releases from, whose screen a one-tap releasing opens. */
  ring: string;
  workable: boolean;
  /** It has one winning charm set and no guided First, so its slip unthreads it in one tap, with no surface. */
  oneTap: boolean;
  /** The shop's line under the ring on a one-tap releasing's screen, from the API; null when the releasing has a choice. */
  line: string | null;
}

/** The night's slip for a releasing: its price is the morning it sleeps through, said in those words (the owner's
 * ruling: a slept-through morning is fine only if foreseen), and who that morning would have brought. */
export function releaseFacts(work: ReleaseWorkView, wall: RingView[], ledger: LedgerView[], costs: CostsView): ReleaseFacts {
  return {
    kind: 'release',
    ring: work.ring,
    visit: work.visit,
    release: work.release,
    guided: costs.mornings_slept === 0,
    title: wall.find((r) => r.ring === work.ring)?.name ?? 'A keeping',
    who: ledger.find((e) => e.visit === work.visit)?.villager.name ?? '',
    due: `By ${dayText(work.due)}`,
    price: priced(['Takes the night', "You'll sleep through tomorrow morning", markText(work.sticks_mark, true)]),
    later: laterText(work.later.map((p) => p.name)),
    workable: work.workable,
    oneTap: work.one_tap,
    line: work.line,
  };
}

/** A commission's owed calling back, as its slip offers it and the bottle surface names it. */
export interface CallFacts extends CallJob {
  kind: 'call';
  workable: boolean;
}

/** The night's slip for a calling back: its price is the night and the keeping price in years, from the API. */
export function callFacts(work: CallWorkView, stock: StateView['stock'], costs: CostsView): CallFacts {
  return {
    kind: 'call',
    visit: work.visit,
    calling: work.calling,
    title: work.name,
    who: work.villager.name,
    due: work.due !== null ? `By ${dayText(work.due)}` : work.stays_until !== null ? untilNightText(work.stays_until) : '',
    price: priced([takesFigure(work.hours), costFigure(work.years), markText(work.sticks_mark, false),
      yearsAfterParts(costs), lastYearsText(costs)]),
    years: figure(`−${plural(work.years, 'year')}`, `Sealing it costs ${plural(work.years, 'year')}`, 'Sealing'),
    held: Object.fromEntries(stock.map((s) => [s.id, s.count])),
    workable: work.workable,
  };
}

/** A commission's owed forgetting, as its slip offers it and the forgetting surface names it. */
export interface ForgetFacts extends ForgetJob {
  kind: 'forget';
  /** "You have too few memories to give for it.": said on the slip when even the fewest is more than the recipes
   * made, so the bundle is greyed before it is opened (the API's `short_of_memories`); empty otherwise. */
  short: string;
  workable: boolean;
}

/** The night's slip for a forgetting: its price is the night and the fewest memories it can cost, from the API. */
export function forgetFacts(work: ForgetWorkView, ledger: LedgerView[]): ForgetFacts {
  const who = ledger.find((e) => e.visit === work.visit)?.villager.name ?? '';
  return {
    kind: 'forget',
    visit: work.visit,
    forgetting: work.forgetting,
    title: 'A forgetting',
    who,
    due: `By ${dayText(work.due)}`,
    price: priced(['Takes the night', figure(plural(work.fewest, 'memory', 'memories'),
      `Costs at least ${plural(work.fewest, 'memory', 'memories')}`, 'At least'), markText(work.sticks_mark, false)]),
    blanks: work.blanks,
    short: work.short_of_memories ? 'You have too few memories to give for it.' : '',
    workable: work.workable,
  };
}

/** Staying up the night, as the table offers it: the price is said before the player commits, in the owner's words. */
export interface StayUpFacts {
  price: Part[];
  later: string;
  workable: boolean;
}

export function stayUpFacts(offer: StayUpView): StayUpFacts {
  return {
    price: [figure(`+${offer.hours} h`, `Buys ${offer.hours} more hours`), "You'll sleep through tomorrow morning"],
    later: laterText(offer.later.map((p) => p.name)),
    workable: offer.workable,
  };
}

/** "3 years spent": the toll on the shopkeeper, shown plainly until the portrait can carry it. */
export function yearsFigure(costs: CostsView): Figure {
  return figure(`${plural(costs.years_spent, 'year')} spent`, `${plural(costs.years_spent, 'year')} spent`);
}

export interface BackRoom {
  rings: RingFacts[];
  work: WorkFacts[];
  releases: ReleaseFacts[];
  callings: CallFacts[];
  forgettings: ForgetFacts[];
  /** Staying up the night; null outside the night. */
  stayUp: StayUpFacts | null;
  years: Figure;
}

export function backRoomFrom(state: StateView): BackRoom {
  return {
    rings: state.wall.map((r) => ringFacts(r, state.costs)),
    work: state.night_work.map((w) => workFacts(w, state.wall, state.ledger, state.costs)),
    releases: state.release_work.map((w) => releaseFacts(w, state.wall, state.ledger, state.costs)),
    callings: state.call_work.map((w) => callFacts(w, state.stock, state.costs)),
    forgettings: state.forget_work.map((w) => forgetFacts(w, state.ledger)),
    stayUp: state.stay_up === null ? null : stayUpFacts(state.stay_up),
    years: yearsFigure(state.costs),
  };
}
