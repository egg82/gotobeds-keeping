// What the talk slip reads: the reply to the last command (if any), then the lines of the beat now at the counter, one
// at a time. Who is drawn and which cue plays come from fields on the lines, never from their words.
import type { CounterView, LineView, PersonView } from '../../api';

type Span = LineView['spans'][number];

/** One thing the slip says, with the people the page may draw for it. */
export interface Item {
  line: LineView;
  people: PersonView[];
  /** Said in the slot the command ended, so read there and counted apart from what is said where play lands. */
  in_ended_slot?: boolean;
}

export interface Talk {
  items: Item[];
  /** More is read in the next slot (`time/leaving.ts`): the last item here is not the end, and nothing is offered at it. */
  goesOn?: true;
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

/** The person drawn while an item is read: the speaker's own entry; a shop line keeps the beat's first person; a line in
 * a hand (Ebba's) draws nobody. */
export function personOf(item: Item): PersonView | null {
  const speaker = item.line.speaker;
  if (item.line.hand === 'ebba') return null;  // written in her hand: she has no face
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
  return talk.goesOn !== true && index >= talk.items.length - 1;
}

/** Where the pager stands at item `index`: its place and size among the items that share the item's `winter` field and
 * its `in_ended_slot`, so the passage (the composed line and its lines) counts apart from the scenes after it, and what
 * was said in the slot that ended apart from what is said in the next. */
export function pagerOf(talk: Talk, index: number): { at: number; total: number } {
  const part = (i: number): string => {
    const { line, in_ended_slot: ended } = talk.items[i] as Item;
    return `${line.winter ?? false} ${ended ?? false}`;
  };
  let start = index;
  let end = index;
  while (start > 0 && part(start - 1) === part(index)) start--;
  while (end < talk.items.length - 1 && part(end + 1) === part(index)) end++;
  return { at: index - start, total: end - start + 1 };
}

/** What a span links to as `kind:id` pairs, or null for plain text. Keyed on the span's `points_at` field alone. */
export function pointsOf(span: Span): string | null {
  return span.points_at.length === 0 ? null : span.points_at.map((p) => `${p.kind}:${p.id}`).join(' ');
}
