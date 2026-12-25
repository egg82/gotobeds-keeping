// Opening a releasing from the back room: fetch the case's public table as the save's ring hangs, then push the
// surface over the room.
import { getUnthreading, type UnthreadingView } from '../api';
import type { StateStack } from '../shell/stack';
import { UnthreadingState, type Done, type Job } from './state';

/** Pushes the surface for `job`, with what a reload found `pencilled` on it and, for a walk-through it found open, the
 * keeping as it hung before the commit (`walked`); false when the table could not be fetched (the room stays as it is). */
export async function openUnthreading(
  stack: StateStack, at: { saveId: number; commands: number; job: Job }, onDone: Done, fetcher: typeof fetch = fetch,
  pencilled?: readonly string[], walked: UnthreadingView | null = null,
): Promise<boolean> {
  const over = stack.top();
  const table = walked !== null ? { ok: true as const, value: walked } : await getUnthreading(at.saveId, at.job.release, fetcher);
  if (!table.ok) return false;
  if (stack.top() !== over) return true; // the player went elsewhere meanwhile
  stack.push(new UnthreadingState(stack, { ...at, table: table.value }, onDone, pencilled, walked !== null));
  return true;
}
