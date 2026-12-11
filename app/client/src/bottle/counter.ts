// An everyday bottle made up at the counter: the ask visit's pick that performs a bottle (`PickView.daylight`) opens the bottle
// surface straight over the counter, priced at the serve hour the API gives (`serve_hours`), with no years and no ring.
import type { CounterView, StockView } from '../api';
import { takesFigure } from '../counter/facts';
import type { Job } from './state';

type PickView = NonNullable<CounterView['picks']>[number];

/** The pick of the ask visit at the counter that makes up a bottle, or null. */
export function bottlePick(visit: CounterView | null): PickView | null {
  return visit?.kind === 'ask' && visit.terms == null ? (visit.picks ?? []).find((p) => p.daylight?.kind === 'bottle') ?? null : null;
}

/** The surface's job for `visit`'s bottle pick, or null when it has none. */
export function counterJob(visit: CounterView | null, stock: StockView[]): Job | null {
  const pick = bottlePick(visit);
  if (visit === null || pick === null || pick.daylight === null) return null;
  const takes = takesFigure(visit.serve_hours);
  return {
    visit: visit.beat, calling: pick.daylight.case, title: 'A bottle for the step', who: visit.who[0]?.name ?? '', due: '',
    price: [takes], years: takes, held: Object.fromEntries(stock.map((s) => [s.id, s.count])), first: pick.daylight.first,
  };
}
