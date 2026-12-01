// Sending a command and working out what the counter shows next. The page decides nothing: it sends what the player did
// and draws what comes back (docs/engineering.md, "Shape: API first").
import { getState, postCommand, type DayView } from '../../api';
import { counterFrom, type Counter } from '../facts';
import type { Item } from './talk';

/** What the shop says when the api cannot be reached: the calm closed state, not a refusal. */
export const DOWN_LINE = 'The shop is closed for now.';

export type Step =
  /** The counter changed: draw `counter`, reading `replies` before its own lines. `passed` is the days a wait went through. */
  | { kind: 'moved'; counter: Counter; replies: Item[]; passed: DayView[] }
  /** Nothing changed: keep what is drawn. A refusal has no `message` (the control that sent it shakes); only `DOWN_LINE` does. */
  | { kind: 'held'; message: string | null };

/** The people a reply may be drawn with: whoever was at the counter, and whoever waits on the ledger. */
function poolOf(counter: Counter) {
  return [...(counter.visit?.who ?? []), ...counter.ledger.map((entry) => entry.villager)];
}

async function reload(current: Counter, fetcher: typeof fetch): Promise<Step> {
  const state = await getState(current.saveId, fetcher);
  if (!state.ok) return { kind: 'held', message: DOWN_LINE };
  return { kind: 'moved', counter: counterFrom(state.value), replies: [], passed: [] };
}

export async function play(
  current: Counter, kind: string, payload: Record<string, string>, fetcher: typeof fetch = fetch,
): Promise<Step> {
  const outcome = await postCommand(current.saveId, current.commands, kind, payload, fetcher);
  switch (outcome.kind) {
    case 'played': {
      const people = poolOf(current);
      const replies = outcome.result.said.map((line): Item => ({ line, people }));
      return { kind: 'moved', counter: counterFrom(outcome.result.state), replies, passed: outcome.result.passed };
    }
    case 'stale':
      return reload(current, fetcher);
    case 'refused':
      return { kind: 'held', message: null };
    case 'down':
      return { kind: 'held', message: DOWN_LINE };
  }
}
