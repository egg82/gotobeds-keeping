// What the front screens offer, decided from what the api said. The screens draw these and decide nothing.
import type { SaveInfo, SaveList } from '../api';
import { dayText } from '../counter/facts';
import { newestSave } from '../counter/load';
import { DOWN_LINE, LIMIT_LINE, moves, number, tooMany } from './text';
import type { JoinPreview, Result, Why } from './calls';

/** A save as its slip reads: its number always, and the in-game date and village once the page can read them; `place` is the
 * ending's title once play is over (the server sends it, and sends no village then). */
export interface Slip {
  number: string;
  date: string | null;
  place: string | null;
  feast: string | null;
}

export function slipOf(save: SaveInfo): Slip {
  const s = save.summary;
  if (s === null) return { number: number(save.number), date: null, place: null, feast: null };
  return {
    number: number(save.number),
    date: dayText({ ...s, years_ahead: 0 }),
    place: s.ended ?? (s.village_names.length > 0 ? s.village_names.join(' · ') : null),
    feast: s.feast?.name ?? null,
  };
}

/** The line a call that failed leaves on the page, or null when the failure is the player's own (shown by its screen). */
export function failLine(reason: Why): string {
  return reason === 'limit' ? LIMIT_LINE : DOWN_LINE;
}

export type Menu =
  | { kind: 'begin' }
  | { kind: 'continue'; newest: SaveInfo; count: number }
  | { kind: 'closed'; line: string };

/** The title's way in: begin on a first visit, continue from the newest save after, or a closed shop with its reason. */
export function menuFor(list: Result<SaveList>): Menu {
  if (!list.ok) return { kind: 'closed', line: failLine(list.why) };
  const newest = newestSave(list.value.saves);
  return newest === undefined ? { kind: 'begin' } : { kind: 'continue', newest, count: list.value.saves.length };
}

/** The shelf's New slot shows only while the account has room: an option the rules refuse is not offered. */
export function hasRoom(list: SaveList): boolean {
  return list.saves.length < list.max_saves;
}

export type Look =
  | { kind: 'ready'; line: string }
  | { kind: 'same'; line: string }
  | { kind: 'over'; line: string }
  | { kind: 'refused'; line: string };

/** What the page says after looking a code up, and whether Join is live. `mine` is the browser's own save count, for the over-cap line. */
export function lookFor(found: Result<JoinPreview>, mine: SaveList | null, same: string, badCode: string): Look {
  if (found.ok) {
    const p = found.value;
    return p.same_account ? { kind: 'same', line: same } : { kind: 'ready', line: moves(p.here.length, p.there.length) };
  }
  if (found.why === 'over') return { kind: 'over', line: tooMany(mine?.saves.length ?? null, mine?.max_saves ?? 5) };
  return { kind: 'refused', line: found.why === 'bad-code' ? badCode : failLine(found.why) };
}
