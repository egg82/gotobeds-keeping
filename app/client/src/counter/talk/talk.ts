// What the talk slip reads: the reply to the last command (if any), then the lines of the beat now at the counter, one
// at a time. Who is drawn and which cue plays come from fields on the lines, never from their words.
import type { CounterView, LineView, PersonView } from '../../api';
import type { Counter } from '../facts';

type Span = LineView['spans'][number];

/** One thing the slip says, with the people the page may draw for it. */
export interface Item {
  line: LineView;
  people: PersonView[];
}

export interface Talk {
  items: Item[];
}

/** `replies` (the lines a command answered with) come first, then the beat's own lines. A visit asking its terms lists
 * the lines that promised its work, which the reply to that promise has just said, so after a reply they are not read
 * twice. With nobody at the counter, a done slot's `closing` vignette is the last line. */
export function talkFor(visit: CounterView | null, replies: Item[], closing: LineView | null = null): Talk {
  const asking = visit?.terms != null && replies.length > 0;
  const own = (asking ? [] : visit?.lines ?? []).map((line): Item => ({ line, people: visit?.who ?? [] }));
  const last: Item[] = visit === null && closing !== null ? [{ line: closing, people: [] }] : [];
  return { items: [...replies, ...own, ...last] };
}

/** True when `after` is the showing `before` already drew: the same beat, in the same slot of the same day, and the
 * command said nothing new. Its lines were read, so the slip stays where it was (a make at the mortar, a page closed). */
export function sameShowing(before: Counter | null, after: Counter, replies: Item[]): boolean {
  const was = before?.visit?.beat;
  return was !== undefined && replies.length === 0 && was === after.visit?.beat
    && before?.day.number === after.day.number && before?.slot.id === after.slot.id;
}

/** Where the slip stands once `after` comes back from a command sent at `index` of a talk that began with `read` replies:
 * the same line of the beat's own when it is the same showing (the replies before it are gone from the new talk, so the
 * place moves back by as many), else the top. */
export function keptIndex(before: Counter | null, after: Counter, replies: Item[], index: number, read: number): number {
  return sameShowing(before, after, replies) ? Math.max(0, index - read) : 0;
}

/** The person drawn while an item is read: the speaker's own entry; a shop line keeps the beat's first person. */
export function personOf(item: Item): PersonView | null {
  const speaker = item.line.speaker;
  if (speaker.kind === 'shop') return item.people[0] ?? null;
  return item.people.find((p) => p.id === speaker.id) ?? null;
}

/** The first cue a line carries, or null. */
export function cueOf(line: LineView): string | null {
  for (const span of line.spans) if (span.cue !== null) return span.cue;
  return null;
}

/** True once the slip has shown its last item: the beat's choices come up then, and not before. */
export function atEnd(talk: Talk, index: number): boolean {
  return index >= talk.items.length - 1;
}

/** What a span links to as `kind:id` pairs, or null for plain text. Keyed on the span's `points_at` field alone. */
export function pointsOf(span: Span): string | null {
  return span.points_at.length === 0 ? null : span.points_at.map((p) => `${p.kind}:${p.id}`).join(' ');
}
