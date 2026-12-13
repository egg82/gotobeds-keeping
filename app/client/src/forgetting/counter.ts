// A smoke bound at the counter: the ask visit's pick that performs a smoke (`PickView.daylight`) opens the forgetting
// surface straight over the counter, priced at the serve hour the API gives (`serve_hours`), with no night and no memory.
import type { CounterView } from '../api';
import { capitalise, takesFigure } from '../counter/facts';
import { usesNeedsText } from '../counter/needs';
import type { Job } from './state';

type PickView = NonNullable<CounterView['picks']>[number];

/** The pick of the ask visit at the counter that binds a smoke, or null. */
export function smokePick(visit: CounterView | null): PickView | null {
  return visit?.kind === 'ask' && visit.terms == null ? (visit.picks ?? []).find((p) => p.daylight?.kind === 'smoke') ?? null : null;
}

/** The surface's job for `visit`'s smoke pick, or null when it has none. */
export function counterJob(visit: CounterView | null): Job | null {
  const pick = smokePick(visit);
  if (visit === null || pick === null || pick.daylight === null) return null;
  return {
    visit: visit.beat, forgetting: pick.daylight.case, title: 'A bundle for smoking', who: visit.who[0]?.name ?? '', due: '',
    price: [takesFigure(visit.serve_hours), ...(pick.needs.length > 0 ? [capitalise(usesNeedsText(pick.needs))] : [])], blanks: [], first: pick.daylight.first,
  };
}
