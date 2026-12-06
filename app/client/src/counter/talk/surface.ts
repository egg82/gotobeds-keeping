// The work surface the visitor at the counter offers, laid over the counter: a diagnosis's case, or an ask's everyday
// bottle (`bottle/counter.ts`), knot (`threading/counter.ts`) or smoke (`forgetting/counter.ts`). Each fetches its table first; false when it could not be
// opened.
import type { CounterView, Outcome } from '../../api';
import { openBottle } from '../../bottle/open';
import { counterJob } from '../../bottle/counter';
import { counterJob as smokeJob } from '../../forgetting/counter';
import { openForgetting } from '../../forgetting/open';
import type { Plan as Burn } from '../../forgetting/reading';
import { openCase } from '../../diagnosis/open';
import { counterJob as knotJob } from '../../threading/counter';
import { openThreading } from '../../threading/open';
import type { Plan } from '../../diagnosis/reading';
import type { StateStack } from '../../shell/stack';
import type { Counter } from '../facts';

/** What a reload found pencilled on the surface: a diagnosis's marks, a bottle's layers, a knot's cord, or a smoke's bundle. */
export interface Pencilled { plan?: Plan; list?: readonly string[]; cord?: { ring: readonly (string | null)[]; picked: string | null }; burn?: Burn }

export function openSurface(stack: StateStack, counter: Counter, visit: CounterView, back: (outcome: Outcome | null) => void,
  pencilled: Pencilled = {}, walked = false): Promise<boolean> {
  const job = counterJob(visit, counter.stock);
  const at = { saveId: counter.saveId, commands: counter.commands };
  if (job !== null) return openBottle(stack, { ...at, job }, back, fetch, pencilled.list, walked);
  const knot = knotJob(visit);
  if (knot !== null) return openThreading(stack, { ...at, job: knot }, back, fetch, pencilled.cord, walked);
  const smoke = smokeJob(visit);
  if (smoke !== null) return openForgetting(stack, { ...at, job: smoke }, back, fetch, pencilled.burn, walked);
  return openCase(stack, counter.saveId, counter.commands, visit, back, fetch, pencilled.plan, walked);
}
