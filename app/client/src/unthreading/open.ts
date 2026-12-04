// Opening a releasing from the back room: fetch the case's public table as the save's ring hangs, then push the
// surface over the room.
import { getUnthreading } from '../api';
import type { StateStack } from '../shell/stack';
import { UnthreadingState, type Done, type Job } from './state';

/** Pushes the surface for `job`, with what a reload found `pencilled` on it; false when the table could not be fetched (the room stays as it is). */
export async function openUnthreading(
  stack: StateStack, at: { saveId: number; commands: number; job: Job }, onDone: Done, fetcher: typeof fetch = fetch,
  pencilled?: readonly string[],
): Promise<boolean> {
  const table = await getUnthreading(at.saveId, at.job.release, fetcher);
  if (!table.ok) return false;
  stack.push(new UnthreadingState(stack, { ...at, table: table.value }, onDone, pencilled));
  return true;
}
