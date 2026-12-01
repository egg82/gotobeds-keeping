// Opening a forgetting from the back room: fetch the case's public table, then push the surface over the room.
import { getForgetting } from '../api';
import type { StateStack } from '../shell/stack';
import { ForgettingState, type Done, type Job } from './state';

/** Pushes the surface for `job`; false when the table could not be fetched (the room stays as it is). */
export async function openForgetting(
  stack: StateStack, at: { saveId: number; commands: number; job: Job }, onDone: Done, fetcher: typeof fetch = fetch,
): Promise<boolean> {
  const table = await getForgetting(at.job.forgetting, fetcher);
  if (!table.ok) return false;
  stack.push(new ForgettingState(stack, { ...at, table: table.value }, onDone));
  return true;
}
