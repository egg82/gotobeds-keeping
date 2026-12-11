// A daylight knot tied at the counter: the ask visit's pick that performs a knot (`PickView.daylight`) opens the threading
// surface straight over the counter, priced at the serve hour the API gives (`serve_hours`), with no years and no ring.
import type { CounterView } from '../api';
import { takesFigure } from '../counter/facts';
import type { Job } from './state';

type PickView = NonNullable<CounterView['picks']>[number];

/** The pick of the ask visit at the counter that ties a knot, or null. */
export function knotPick(visit: CounterView | null): PickView | null {
  return visit?.kind === 'ask' && visit.terms == null ? (visit.picks ?? []).find((p) => p.daylight?.kind === 'knot') ?? null : null;
}

/** The surface's job for `visit`'s knot pick, or null when it has none. */
export function counterJob(visit: CounterView | null): Job | null {
  const pick = knotPick(visit);
  if (visit === null || pick === null || pick.daylight === null) return null;
  return {
    tie: { kind: 'daylight', visit: visit.beat }, threading: pick.daylight.case, title: 'A knotted thread',
    who: visit.who[0]?.name ?? '', due: '', price: [takesFigure(visit.serve_hours)], sidePrice: null, first: pick.daylight.first,
  };
}
