// Opening a threading from the back room: fetch the case's public table, then push the surface over the room.
import { getThreading } from '../api';
import type { StateStack } from '../shell/stack';
import { ThreadingState, type Done, type Job } from './state';

/** Pushes the surface for `job`; false when the table could not be fetched (the room stays as it is). */
export async function openThreading(
  stack: StateStack, at: { saveId: number; commands: number; job: Job }, onDone: Done, fetcher: typeof fetch = fetch,
): Promise<boolean> {
  const table = await getThreading(at.job.threading, fetcher);
  if (!table.ok) return false;
  stack.push(new ThreadingState(stack, { ...at, table: table.value }, onDone));
  return true;
}
