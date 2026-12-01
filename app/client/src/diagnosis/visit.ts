// Which visits have a diagnosis to open.
import type { CounterView } from '../api';

/** The case id of a diagnosis beat, or null for a visit that has none (a trade, a scene, an empty counter). */
export function caseOf(visit: CounterView | null): string | null {
  return visit !== null && visit.kind === 'diagnosis' ? visit.case : null;
}
