// The work surface the visitor at the counter offers, laid over the counter: a diagnosis's case, or an ask's everyday
// bottle (`bottle/counter.ts`). Each fetches its table first; false when it could not be opened.
import type { CounterView, Outcome } from '../../api';
import { openBottle } from '../../bottle/open';
import { counterJob } from '../../bottle/counter';
import { openCase } from '../../diagnosis/open';
import type { Plan } from '../../diagnosis/reading';
import type { StateStack } from '../../shell/stack';
import type { Counter } from '../facts';

/** What a reload found pencilled on the surface: a diagnosis's marks, or a bottle's layers. */
export interface Pencilled { plan?: Plan; list?: readonly string[] }

export function openSurface(stack: StateStack, counter: Counter, visit: CounterView, back: (outcome: Outcome | null) => void,
  pencilled: Pencilled = {}, walked = false): Promise<boolean> {
  const job = counterJob(visit, counter.stock);
  if (job !== null) return openBottle(stack, { saveId: counter.saveId, commands: counter.commands, job }, back, fetch, pencilled.list, walked);
  return openCase(stack, counter.saveId, counter.commands, visit, back, fetch, pencilled.plan, walked);
}
