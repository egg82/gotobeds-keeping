// Sending a command and working out what the counter shows next. The page decides nothing: it sends what the player did
// and draws what comes back (docs/engineering.md, "Shape: API first").
import { getState, postCommand } from '../../api';
import { counterFrom, type Counter } from '../facts';
import { DOWN_LINE, refusalLine, STALE_LINE } from './refusals';
import type { Item } from './talk';

export type Step =
  /** The counter changed: draw `counter`, reading `replies` before its own lines. */
  | { kind: 'moved'; counter: Counter; replies: Item[]; message: string | null }
  /** Nothing changed: keep what is drawn and say `message`. */
  | { kind: 'held'; message: string };

/** The people a reply may be drawn with: whoever was at the counter, and whoever waits on the ledger. */
function poolOf(counter: Counter) {
  return [...(counter.visit?.who ?? []), ...counter.ledger.map((entry) => entry.villager)];
}

async function reload(current: Counter, fetcher: typeof fetch): Promise<Step> {
  const state = await getState(current.saveId, fetcher);
  if (!state.ok) return { kind: 'held', message: DOWN_LINE };
  return { kind: 'moved', counter: counterFrom(state.value), replies: [], message: STALE_LINE };
}

export async function play(
  current: Counter, kind: string, payload: Record<string, string>, fetcher: typeof fetch = fetch,
): Promise<Step> {
  const outcome = await postCommand(current.saveId, current.commands, kind, payload, fetcher);
  switch (outcome.kind) {
    case 'played': {
      const people = poolOf(current);
      const replies = outcome.result.said.map((line): Item => ({ line, people }));
      return { kind: 'moved', counter: counterFrom(outcome.result.state), replies, message: null };
    }
    case 'stale':
      return reload(current, fetcher);
    case 'refused':
      return { kind: 'held', message: refusalLine(outcome.code) };
    case 'down':
      return { kind: 'held', message: DOWN_LINE };
  }
}
