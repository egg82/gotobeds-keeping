// What the back room says, drawn from the API's fields: each ring on the wall, each piece of the night's work, and what
// the workings have cost. Words here present explicit fields (`is_due`, `renewal`, `years`, a day's feast); nothing is
// decided.
import type { CallWorkView, ForgetWorkView, LedgerView, NightWorkView, ReleaseWorkView, RingView, StateView, StayUpView, CostsView } from '../api';
import { dayText, laterYear, takesFigure, lapsedNightText } from '../counter/facts';
import { figure, plural, type Figure, type Part } from '../counter/figure';
import { needsLines, usesPart } from '../counter/needs';
import { costFigure, holdsText, lastYearsText, markText, priced, sidePriceOf, yearsAfterParts } from './price';
import type { LetGoAsk } from '../counter/time/let-it-go';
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
  /** The night's work lists it: it is renewed from its night slip, and the wall's bar offers no Renew for it. */
  night: boolean;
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

function renewFacts(ring: RingView, costs: CostsView): RenewFacts | null {
  const renewal = ring.renewal;
  if (renewal === null || ring.holds_through === null) return null;
  return {
    ring: ring.ring,
    title: ring.name,
    who: ring.asked_by.name,
    due: `Gives way after ${dayText(ring.holds_through)}`,
    price: priced([takesFigure(renewal.hours), costFigure(renewal.years), markText(renewal.sticks_mark, false, renewal.mark_on, renewal.flips_mark),
      yearsAfterParts(costs), lastYearsText(costs)]),
    workable: renewal.workable,
    refused: renewal.refused,
    line: renewal.line,
    night: renewal.night_work,
  };
}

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

/** What the wall says of a ring: its slack days, its due day, the day it gives way when the shopkeeper chose to let it, or,
 * for a calling back, that it has no due date. */
function ringState(ring: RingView): string {
  if (ring.due === null || ring.holds_through === null) return 'no due date';
  if (ring.let_lapse) return `gives way after ${dayName(ring.holds_through)}`;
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
  /** The first keeping the save has met: its guided First plays. */
  first: boolean;
  title: string;
  who: string;
  due: string;
  /** What tying it off costs, said before the player commits: the night's hours and the years. */
  price: Part[];
  /** What it costs when the ring holds the side effect too, given the side subject's name; null with no side effect. */
  sidePrice: ((name: string) => Part[]) | null;
  years: number;
  workable: boolean;
  /** Why the slip is greyed; null while it is workable. */
  why: string | null;
}

export function workFacts(work: NightWorkView, wall: RingView[], ledger: LedgerView[], costs: CostsView, took: StateView['night_taken_by']): WorkFacts {
  return {
    visit: work.visit,
    tie: { kind: 'thread', visit: work.visit },
    threading: work.threading,
    first: work.first,
    title: wall.find((r) => r.ring === work.ring)?.name ?? 'A keeping',
    who: ledger.find((e) => e.visit === work.visit)?.villager.name ?? '',
    due: `By ${dayText(work.due)}`,
    price: priced([takesFigure(work.hours), costFigure(work.years), holdsText(work),
      markText(work.sticks_mark, false, work.mark_on, work.flips_mark), yearsAfterParts(costs), lastYearsText(costs)]),
    sidePrice: sidePriceOf(work, costs),
    years: work.years,
    workable: work.workable,
    why: nightWhy(work.refused, null, took),
  };
}

/** A commission's owed releasing, as its slip offers it and the releasing surface names it. */
export interface ReleaseFacts extends ReleaseJob {
  kind: 'release';
  /** The wall ring it releases from, whose screen a one-tap releasing opens. */
  ring: string;
  workable: boolean;
  /** Why the slip is greyed; null while it is workable. */
  why: string | null;
  /** It has one winning charm set and no guided First, so its slip unthreads it in one tap, with no surface. */
  oneTap: boolean;
  /** The shop's line under the ring on a one-tap releasing's screen, from the API; null when the releasing has a choice. */
  line: string | null;
}

/** The night's slip for a releasing: its price is the morning it sleeps through, said in those words (the owner's
 * ruling: a slept-through morning is fine only if foreseen), and who that morning would have brought. */
export function releaseFacts(work: ReleaseWorkView, wall: RingView[], ledger: LedgerView[], costs: CostsView, took: StateView['night_taken_by']): ReleaseFacts {
  return {
    kind: 'release',
    ring: work.ring,
    visit: work.visit,
    release: work.release,
    first: work.first,
    title: wall.find((r) => r.ring === work.ring)?.name ?? 'A keeping',
    who: ledger.find((e) => e.visit === work.visit)?.villager.name ?? '',
    due: `By ${dayText(work.due)}`,
    price: priced(['Takes the night', "You'll sleep through tomorrow morning",
      work.rules_out_stay_up ? 'No staying up tonight after this' : null, markText(work.sticks_mark, true, work.mark_on, work.flips_mark)]),
    later: laterText(work.later.map((p) => p.name)),
    workable: work.workable,
    why: nightWhy(work.refused, work.spent_by, took),
    oneTap: work.one_tap,
    line: work.line,
  };
}

/** A commission's owed calling back, as its slip offers it and the bottle surface names it. */
export interface CallFacts extends CallJob {
  kind: 'call';
  workable: boolean;
  /** Why the slip is greyed; null while it is workable. */
  why: string | null;
  leftWithYou: string | null;
  /** Letting a lapsed working go, which ends the stay: what the confirm says; null for a working still owed. */
  letGo: LetGoAsk | null;
}

/** The night's slip for a calling back: its price is the night and the keeping price in years, from the API. */
export function callFacts(work: CallWorkView, stock: StateView['stock'], costs: CostsView, took: StateView['night_taken_by']): CallFacts {
  return {
    kind: 'call',
    visit: work.visit,
    calling: work.calling,
    title: work.name,
    who: work.villager.name,
    due: work.due !== null ? `By ${dayText(work.due)}` : work.stays_until !== null ? lapsedNightText(work.stays_until) : '',
    price: priced([takesFigure(work.hours), costFigure(work.years), markText(work.sticks_mark, false, work.mark_on, work.flips_mark),
      yearsAfterParts(costs), lastYearsText(costs)]),
    years: figure(`−${plural(work.years, 'year')}`, `Sealing it costs ${plural(work.years, 'year')}`, 'Sealing'),
    held: Object.fromEntries(stock.map((s) => [s.id, s.count])),
    first: work.first,
    workable: work.workable,
    why: nightWhy(work.refused, null, took),
    leftWithYou: work.left_with_you,
    letGo: work.let_go === null ? null : { visit: work.visit, first: work.villager.name.split(' ')[0] ?? work.villager.name, view: work.let_go },
  };
}

/** A commission's owed forgetting, as its slip offers it and the forgetting surface names it. */
export interface ForgetFacts extends ForgetJob {
  kind: 'forget';
  /** Why the slip is greyed before the bundle opens: too few memories (`short_of_memories`), then `needsLines`. */
  short: string[];
  workable: boolean;
  /** Why the slip is greyed for the night, not for the memories (`short` says that); null otherwise. */
  why: string | null;
}

/** The night's slip for a forgetting: its price is the night and the fewest memories it can cost, from the API. */
export function forgetFacts(work: ForgetWorkView, ledger: LedgerView[], took: StateView['night_taken_by']): ForgetFacts {
  const who = ledger.find((e) => e.visit === work.visit)?.villager.name ?? '';
  return {
    kind: 'forget',
    visit: work.visit,
    forgetting: work.forgetting,
    title: 'A forgetting',
    who,
    due: `By ${dayText(work.due)}`,
    price: priced(['Takes the night', figure(plural(work.fewest, 'memory', 'memories'),
      `Costs at least ${plural(work.fewest, 'memory', 'memories')}`, 'At least'), usesPart(work.needs), markText(work.sticks_mark, false, work.mark_on, work.flips_mark)]),
    blanks: work.blanks,
    first: work.first,
    short: [...(work.short_of_memories ? ['You have too few memories to give for it.'] : []), ...needsLines(work.needs)],
    workable: work.workable,
    why: nightWhy(work.refused, null, took),
  };
}

/** Staying up the night, as the table offers it: the price is said before the player commits, in the owner's words. */
export interface StayUpFacts {
  price: Part[];
  later: string;
  workable: boolean;
  /** Why the card is greyed; null while it is workable. */
  why: string | null;
}

export function stayUpFacts(offer: StayUpView, took: StateView['night_taken_by']): StayUpFacts {
  return {
    price: priced([figure(`+${offer.hours} h`, `Buys ${offer.hours} more hours`), "You'll sleep through tomorrow morning",
      offer.rules_out_releasing ? 'No unthreading tonight after this' : null]),
    later: laterText(offer.later.map((p) => p.name)),
    workable: offer.workable,
    why: nightWhy(offer.refused, offer.spent_by, took),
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
    work: state.night_work.map((w) => workFacts(w, state.wall, state.ledger, state.costs, state.night_taken_by)),
    releases: state.release_work.map((w) => releaseFacts(w, state.wall, state.ledger, state.costs, state.night_taken_by)),
    callings: state.call_work.map((w) => callFacts(w, state.stock, state.costs, state.night_taken_by)),
    forgettings: state.forget_work.map((w) => forgetFacts(w, state.ledger, state.night_taken_by)),
    stayUp: state.stay_up === null ? null : stayUpFacts(state.stay_up, state.night_taken_by),
    years: yearsFigure(state.costs),
  };
}
