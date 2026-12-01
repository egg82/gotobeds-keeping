// What the back room says, drawn from the API's fields: each ring on the wall, each piece of the night's work, and what
// the workings have cost. Words here present explicit fields (`is_due`, `years`, a day's feast); nothing is decided.
import type { CostsView, LedgerView, NightWorkView, RingView, StateView } from '../api';
import { dayText, takesText } from '../counter/facts';

export interface RingFacts {
  ring: string;
  name: string;
  /** From its due day the ring sags and asks to be renewed; before it, it hangs tight. */
  slack: boolean;
  state: string;
  /** The face drawn inside the ring, or null to leave the ring empty. */
  face: string | null;
  who: string;
}

/** A day as the wall names it: its feast when it has one ("Michaelmas"), else its date. */
function dayName(day: RingView['due']): string {
  return day.feast?.name ?? dayText(day);
}

export function ringFacts(ring: RingView): RingFacts {
  return {
    ring: ring.ring,
    name: ring.name,
    slack: ring.is_due,
    state: ring.is_due ? 'slack · renew' : `tight till ${dayName(ring.due)}`,
    face: ring.asked_by.portrait,
    who: ring.asked_by.name,
  };
}

function plural(n: number, one: string): string {
  return `${n} ${n === 1 ? one : `${one}s`}`;
}

export interface WorkFacts {
  visit: string;
  threading: string;
  title: string;
  who: string;
  due: string;
  /** What tying it off costs, said before the player commits: the night's hours and the years. */
  price: string;
  years: number;
  workable: boolean;
}

export function workFacts(work: NightWorkView, wall: RingView[], ledger: LedgerView[]): WorkFacts {
  return {
    visit: work.visit,
    threading: work.threading,
    title: wall.find((r) => r.ring === work.ring)?.name ?? 'A keeping',
    who: ledger.find((e) => e.visit === work.visit)?.villager.name ?? '',
    due: `By ${dayText(work.due)}`,
    price: `${takesText(work.hours)} · costs ${plural(work.years, 'year')}`,
    years: work.years,
    workable: work.workable,
  };
}

/** "3 years spent": the toll on the shopkeeper, shown plainly until the portrait can carry it. */
export function yearsText(costs: CostsView): string {
  return `${plural(costs.years_spent, 'year')} spent`;
}

export interface BackRoom {
  rings: RingFacts[];
  work: WorkFacts[];
  years: string;
  /** The shopkeeper has spent the limit: the stub of an ending that is not built yet. */
  marsh: boolean;
}

export function backRoomFrom(state: StateView): BackRoom {
  return {
    rings: state.wall.map(ringFacts),
    work: state.night_work.map((w) => workFacts(w, state.wall, state.ledger)),
    years: yearsText(state.costs),
    marsh: state.costs.walked_into_marsh,
  };
}
