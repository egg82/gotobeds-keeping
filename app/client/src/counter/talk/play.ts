// Sending a command and working out what the counter shows next. The page decides nothing: it sends what the player did
// and draws what comes back (docs/engineering/shipping.md, "Shape: API first, one image, pods split by what scales").
import { getPlace, getState, postCommand, type Outcome, type PlaceView } from '../../api';
import { counterFrom, type Counter } from '../facts';
import { placeAt } from './place';

/** What the shop says when the api cannot be reached: the calm closed state, not a refusal. */
export const DOWN_LINE = 'The shop is closed for now.';

/** What the shop says when this game's log no longer replays under the current rules (`save_refused`): a defect on
 * our side; the save is kept whole, and nothing new is started in its place. */
export const REFUSED_LINE = "This game can't be opened just now. Nothing in it is lost.";

/** What the shop says when this client has sent the most commands a day allows: nothing was written, and play goes on
 * at midnight UTC, when the count starts again. No player at play's pace reaches it, so it names no time. */
export const FULL_DAY_LINE = "The shop can't take any more today. Your game is saved. Come back tomorrow.";

/** What the shop says when the api answered a command with a server error: not a refusal by the rules, and nothing the
 * player did wrong. The plan stays on the table for another try. */
export const FAILED_LINE = 'Something went wrong. Try again in a moment.';

export type Step =
  /** The counter changed: draw `counter`, reading from `place` (what the command said, any days it passed). */
  | { kind: 'moved'; counter: Counter; place: PlaceView }
  /** Nothing changed: keep what is drawn. A refusal by the rules has no `message` (the control that sent it shakes);
   * `DOWN_LINE`, `FULL_DAY_LINE` and `FAILED_LINE` are the only messages. `refusal` is the rules' code and what they
   * allow, when the refusal named what it allows (a bad name). */
  | { kind: 'held'; message: string | null; refusal?: { code: string; allows: string[] } };

async function reload(current: Counter, fetcher: typeof fetch): Promise<Step> {
  const [state, place] = await Promise.all([getState(current.saveId, fetcher), getPlace(current.saveId, fetcher)]);
  if (!state.ok) return { kind: 'held', message: DOWN_LINE };
  return { kind: 'moved', counter: counterFrom(state.value), place: placeAt(state.value.commands, place) };
}

export async function play(
  current: Counter, kind: string, payload: Record<string, string | number | boolean>, fetcher: typeof fetch = fetch,
): Promise<Step> {
  return settle(current, await postCommand(current.saveId, current.commands, kind, payload, fetcher), fetcher);
}

/** What the counter shows next for what a command came to, whoever sent it (the counter, or a work surface over it). */
export async function settle(current: Counter, outcome: Outcome, fetcher: typeof fetch = fetch): Promise<Step> {
  switch (outcome.kind) {
    case 'played':
      return { kind: 'moved', counter: counterFrom(outcome.result.state), place: outcome.result.place };
    case 'stale':
      return reload(current, fetcher);
    case 'refused':
      return outcome.allows === undefined ? { kind: 'held', message: null }
        : { kind: 'held', message: null, refusal: { code: outcome.code, allows: outcome.allows } };
    case 'limited':
      return { kind: 'held', message: FULL_DAY_LINE };
    case 'failed':
      return { kind: 'held', message: FAILED_LINE };
    case 'down':
      return { kind: 'held', message: DOWN_LINE };
  }
}
