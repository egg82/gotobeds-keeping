// Sending a command and working out what the counter shows next. The page decides nothing: it sends what the player did
// and draws what comes back (docs/engineering.md, "Shape: API first").
import { getState, postCommand, type DayView, type LineView, type Outcome, type PersonView } from '../../api';
import { counterFrom, type Counter } from '../facts';
import type { Item } from './talk';

/** What the shop says when the api cannot be reached: the calm closed state, not a refusal. */
export const DOWN_LINE = 'The shop is closed for now.';

/** What the shop says when this game's log no longer replays under the current rules (`save_refused`): a defect on
 * our side; the save is kept whole, and nothing new is started in its place. */
export const REFUSED_LINE = "This game can't be opened just now. Nothing in it is lost.";

/** What the shop says when this client has sent the most commands a day allows: nothing was written, and play goes on
 * at midnight UTC, when the count starts again. No player at play's pace reaches it, so it names no time. */
export const FULL_DAY_LINE = "The shop can't take any more today. Your game is saved. Come back tomorrow.";

export type Step =
  /** The counter changed: draw `counter`, reading `replies` before its own lines. `passed` is the days a wait or a chapter
   * skip went through, and `passing` the shop's own lines that came with them, shown on the turning pages, not as replies. */
  | { kind: 'moved'; counter: Counter; replies: Item[]; passed: DayView[]; passing: LineView[] }
  /** Nothing changed: keep what is drawn. A refusal by the rules has no `message` (the control that sent it shakes);
   * `DOWN_LINE` and `FULL_DAY_LINE` are the only messages. */
  | { kind: 'held'; message: string | null };

/** The people a reply may be drawn with: whoever was at the counter, and, for a villager's line, whoever waits on the
 * ledger (a hand-over answers from the wall). A shop line is drawn with the visitor only, so a remark about the shop's own
 * work never shows a face from the wall. */
function peopleFor(counter: Counter, line: LineView): PersonView[] {
  const here = counter.visit?.who ?? [];
  return line.speaker.kind === 'shop' ? here : [...here, ...counter.ledger.map((entry) => entry.villager)];
}

async function reload(current: Counter, fetcher: typeof fetch): Promise<Step> {
  const state = await getState(current.saveId, fetcher);
  if (!state.ok) return { kind: 'held', message: DOWN_LINE };
  return { kind: 'moved', counter: counterFrom(state.value), replies: [], passed: [], passing: [] };
}

export async function play(
  current: Counter, kind: string, payload: Record<string, string | number | boolean>, fetcher: typeof fetch = fetch,
): Promise<Step> {
  return settle(current, await postCommand(current.saveId, current.commands, kind, payload, fetcher), fetcher);
}

/** What the counter shows next for what a command came to, whoever sent it (the counter, or a work surface over it). */
export async function settle(current: Counter, outcome: Outcome, fetcher: typeof fetch = fetch): Promise<Step> {
  switch (outcome.kind) {
    case 'played': {
      const { said, passed } = outcome.result;
      const onPages = (line: LineView): boolean => passed.length > 0 && line.speaker.kind === 'shop';
      const replies = said.filter((l) => !onPages(l)).map((line): Item => ({ line, people: peopleFor(current, line) }));
      return { kind: 'moved', counter: counterFrom(outcome.result.state), replies, passed, passing: said.filter(onPages) };
    }
    case 'stale':
      return reload(current, fetcher);
    case 'refused':
      return { kind: 'held', message: null };
    case 'limited':
      return { kind: 'held', message: FULL_DAY_LINE };
    case 'down':
      return { kind: 'held', message: DOWN_LINE };
  }
}
