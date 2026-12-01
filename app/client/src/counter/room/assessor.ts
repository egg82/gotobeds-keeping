// Cobb in words beside the water mark: the seal, the recipe book away, his last visit when nobody saw it, what his next
// one brings (and, before Saturday's chalk, what it brings if the mark sticks), Wat's warning and the village's signs.
// The server decides every stage and day; the page only says them.
import type { AssessorView, LineView } from '../../api';
import { dayText, shortDayText } from '../facts';

/** The plaque has room for this many of his lines; the rest wait until the more pressing ones are gone. */
const SHOWN = 3;

function stageName(a: AssessorView, id: string | null): string | null {
  return a.stages.find((s) => s.id === id)?.name ?? null;
}

function lineText(line: LineView): string {
  return line.spans.map((s) => s.text).join('');
}

function sealText(a: AssessorView, today: number): string | null {
  if (a.sealed === null) return null;
  const until = shortDayText(a.sealed.until);
  return a.sealed.first.day <= today ? `Back room sealed until ${until}` : `Back room sealed ${shortDayText(a.sealed.first)} to ${until}`;
}

function nextText(a: AssessorView): string | null {
  const next = a.next_visit;
  if (next === null) return null;
  const on = shortDayText(next.on);
  if (next.known) {
    const name = stageName(a, next.stage);
    return name === null ? null : `Cobb, ${on}: ${name}`;
  }
  const stuck = stageName(a, next.if_stuck);
  return stuck === null || next.if_stuck === next.if_moving ? null : `Cobb, ${on}: ${stuck} if Saturday's mark sticks`;
}

/** The plaque's lines about the Assessor, most pressing first and no more than fit; empty while there is nothing to say. */
export function assessorTexts(a: AssessorView, today: number): string[] {
  const last = a.last_visit;
  const lastName = last !== null && last.news ? stageName(a, last.stage) : null;
  return [
    sealText(a, today),
    a.book_back === null ? null : `Recipe book away until ${shortDayText(a.book_back)}`,
    lastName === null || last === null ? null : `Cobb came ${shortDayText(last.on)}: he ${lastName}`,
    a.warning.length > 0 && a.next_visit !== null ? `Wat warned you: Cobb comes tomorrow at ten` : null,
    nextText(a),
    ...a.signs.map(lineText),
  ].filter((t): t is string => t !== null).slice(0, SHOWN);
}

/** What a visit at the counter says when the seal leaves no night for its work. */
export function sealedText(until: { weekday: string; day_of_month: number; month: number }): string {
  return `The back room is sealed until ${dayText(until)}. Nothing that needs a night can be taken on.`;
}
