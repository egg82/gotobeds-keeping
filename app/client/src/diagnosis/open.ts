// Opening a diagnosis from the counter: fetch the case's public table, then push the work surface over the counter.
import { getCase, type CounterView } from '../api';
import type { StateStack } from '../shell/stack';
import { scriptFor } from './guide';
import { caseOf } from './visit';
import { DiagnosisState, type Done } from './state';
import type { Plan } from './reading';

/** Pushes the work surface for `visit`, with what a reload found `pencilled` on it and whether its walk-through was open
 * (`walked`); false when the table could not be fetched (the counter stays as it is). */
export async function openCase(
  stack: StateStack, saveId: number, commands: number, visit: CounterView, onDone: Done, fetcher: typeof fetch = fetch,
  pencilled?: Plan, walked = false,
): Promise<boolean> {
  const id = caseOf(visit);
  if (id === null) return false;
  const over = stack.top();
  const table = await getCase(saveId, id, fetcher);
  if (!table.ok) return false;
  if (stack.top() !== over) return true; // the player went elsewhere meanwhile
  const script = visit.guided === true ? scriptFor(id) : null;
  stack.push(new DiagnosisState(stack, { saveId, commands, visit, table: table.value, script }, onDone, pencilled, walked));
  return true;
}
