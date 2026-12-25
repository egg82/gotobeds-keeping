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
import { DOWN_LINE, settle, type Step } from './play';

/** What a reload found pencilled on the surface: a diagnosis's marks, a bottle's layers, a knot's cord, or a smoke's bundle. */
export interface Pencilled { plan?: Plan; list?: readonly string[]; cord?: { ring: readonly (string | null)[]; picked: string | null }; burn?: Burn }

function openSurface(stack: StateStack, counter: Counter, visit: CounterView, back: (outcome: Outcome | null) => void,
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

/** The counter's side of a surface: whether a command is out, drawing what one came to, and the focus back in the room. */
export interface Desk { busy(on: boolean): void; apply(step: Step): void; refocus(): void }

/** Opens the visit's surface for `desk`; what the commit came to is settled here when it comes back. */
export function surfaceFor(desk: Desk, stack: StateStack, counter: Counter, visit: CounterView, pencilled?: Pencilled, walked = false): void {
  desk.busy(true);
  const back = (outcome: Outcome | null): void => {
    if (outcome === null) return desk.refocus();
    desk.busy(true);
    void settle(counter, outcome).then((step) => { desk.apply(step); desk.refocus(); });
  };
  void openSurface(stack, counter, visit, back, pencilled, walked).then((opened) => {
    desk.busy(false);
    if (!opened) desk.apply({ kind: 'held', message: DOWN_LINE });
  });
}
