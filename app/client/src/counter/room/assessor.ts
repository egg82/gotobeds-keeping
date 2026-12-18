// Cobb in words: on the plaque the seal, the recipe book away, his last visit when nobody saw it, what his next one
// brings (and, before Saturday's chalk, what it brings if the mark sticks), Wat's warning and his April count of the
// Saltcote children on the day it is taken or first seen; beside the church door's
// chalk the village's signs (design ruling on #92). The server decides every stage and day; the page only says them.
import type { AssessorView, LineView } from '../../api';
import { el } from '../dom';
import { dayText, shortDayText } from '../facts';

/** The plaque has room for this many of his lines; the rest wait until the more pressing ones are gone. */
const SHOWN = 3;
/** A phone's day strip shares its column with the signs, so it keeps this many. */
const PHONE = 2;

/** What the plaque calls him: Mr Cobb, or the server's `unmet_name` until the shopkeeper has met him. */
function who(a: AssessorView): string {
  return a.unmet_name ?? 'Mr Cobb';
}

function stageName(a: AssessorView, id: string | null): string | null {
  return a.stages.find((s) => s.id === id)?.name ?? null;
}

export function lineText(line: LineView): string {
  return line.spans.map((s) => s.text).join('');
}

function sealText(a: AssessorView, today: number): string | null {
  if (a.sealed === null) return null;
  const until = shortDayText(a.sealed.until);
  return a.sealed.first.day <= today ? `Back room sealed until ${until}` : `Back room sealed ${shortDayText(a.sealed.first)} to ${until}`;
}

const ONES = ['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve',
  'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];

/** A count under a hundred in words, as the lines write numbers. */
export function inWords(n: number): string {
  if (n === 0) return 'none';
  if (n < 20) return ONES[n]!;
  const ones = ONES[n % 10]!;
  return ones === '' ? TENS[Math.floor(n / 10)]! : `${TENS[Math.floor(n / 10)]!}-${ones}`;
}

function countText(a: AssessorView, today: number): string | null {
  const c = a.count;
  if (c === null || (c.on.day !== today && !c.news)) return null;
  const said = c.children === c.always ? `${inWords(c.children)}, as it has always been`
    : `${inWords(c.children)}, where it has always been ${inWords(c.always)}`;
  return `${who(a)} counted the Saltcote children: ${said}`;
}

function nextText(a: AssessorView): string | null {
  const next = a.next_visit;
  if (next === null) return null;
  const on = shortDayText(next.on);
  if (next.known) {
    const name = stageName(a, next.stage);
    return name === null ? null : `${who(a)}, ${on}: ${name}`;
  }
  const stuck = stageName(a, next.if_stuck);
  return stuck === null || next.if_stuck === next.if_moving ? null : `${who(a)}, ${on}: ${stuck} if Saturday's mark sticks`;
}

/** His next visit as the day strip's chalk line says it, "Thu: notice", once every reading before it is chalked and the
 * stage is known; null before, or when he does nothing. The plaque's own line gives way to it on a phone. */
export function nextChalkText(a: AssessorView | null): string | null {
  const next = a?.next_visit;
  if (a == null || next == null || !next.known) return null;
  const label = a.stages.find((s) => s.id === next.stage)?.label;
  return label === undefined ? null : `${shortDayText(next.on).slice(0, 3)}: ${label}`;
}

/** The plaque's lines about the Assessor, most pressing first and no more than fit; empty while there is nothing to say. */
export function assessorTexts(a: AssessorView, today: number): string[] {
  return assessorLines(a, today).map((l) => l.text);
}

/** A plaque line, and whether it is what his next visit brings: the one line the player can act on. */
export type LawLine = { text: string; next: boolean };

/** The lines a phone's day strip shows: no more than `PHONE` of them, never dropping his next visit (design ruling on
 * #92), since a seal or the book away also shows in its own place. A next visit folded into the chalk line still counts
 * against the room but is not drawn again (`folded`). */
export function phoneShown(lines: LawLine[], folded = false): boolean[] {
  const shown = lines.map(() => true);
  for (let i = lines.length - 1, extra = lines.length - PHONE; i >= 0 && extra > 0; i--) {
    if (!lines[i]!.next) { shown[i] = false; extra--; }
  }
  return shown.map((s, i) => s && !(folded && lines[i]!.next));
}

/** `assessorTexts` with each line marked. */
export function assessorLines(a: AssessorView, today: number): LawLine[] {
  const last = a.last_visit;
  const lastName = last !== null && last.news ? stageName(a, last.stage) : null;
  const next = nextText(a);
  return [
    sealText(a, today),
    a.book_back === null ? null : `Recipe book away until ${shortDayText(a.book_back)}`,
    lastName === null || last === null ? null : `${shortDayText(last.on)}: ${who(a)} ${lastName}`,
    a.warning.length > 0 && a.next_visit !== null ? `Wat warned you: ${who(a)} comes ${shortDayText(a.next_visit.on)} at ten` : null,
    countText(a, today),
  ].filter((t): t is string => t !== null).slice(0, next === null ? SHOWN : SHOWN - 1).map((text) => ({ text, next: false }))
    .concat(next === null ? [] : [{ text: next, next: true }]);
}

/** The village's signs of turning in a few words each, joined for one line beside the chalk; null while there are none. */
export function signsText(a: AssessorView | null): string | null {
  return a === null || a.signs.length === 0 ? null : a.signs.map((s) => s.label).join(' · ');
}

/** The signs under the window, beside the church door's chalk, each saying itself in full to a pointer or a screen
 * reader; null while there are none. */
export function drawSigns(doc: Document, a: AssessorView | null): HTMLElement | null {
  if (a === null || a.signs.length === 0) return null;
  const box = el(doc, 'p', 'signs');
  a.signs.forEach((s, i) => {
    const sign = el(doc, 'span', 'sign', s.label);
    sign.title = lineText(s.line);
    sign.setAttribute('aria-label', lineText(s.line));
    box.append(...(i === 0 ? [] : [' · ']), sign);
  });
  return box;
}

/** Where the recipe book is: with the county until `back`. Once the shopkeeper has forgotten Ebba it is no longer hers. */
function countyHasBook(back: Parameters<typeof dayText>[0], forgotEbba: boolean): string {
  return `The county has ${forgotEbba ? 'the' : "Ebba's"} recipe book until ${dayText(back)}.`;
}

/** The mortar sheet's word while the county has the recipe book; null while it is home. */
export function bookAwayText(a: AssessorView | null, forgotEbba = false): string | null {
  return a === null || a.book_back === null ? null : `${countyHasBook(a.book_back, forgotEbba)} Only what you know by heart can be made.`;
}

/** A wall note's word when its remedy cannot be made by the day it falls due: the book is away to `back`, and this one is
 * not known by heart. */
export function bookAwayNote(back: Parameters<typeof dayText>[0], forgotEbba = false): string {
  return `${countyHasBook(back, forgotEbba)} You don't know this one by heart.`;
}

/** What a visit at the counter says when the seal leaves no night for its work. */
export function sealedText(until: Parameters<typeof dayText>[0]): string {
  return `The back room is sealed until ${dayText(until)}. Nothing that needs a night can be taken on.`;
}
