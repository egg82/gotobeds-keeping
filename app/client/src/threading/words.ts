// The live reading in words: under each charm what it does now, and the goal's state. Each phrase is picked by a field
// (the charm's `kind`, the reading's `verdict`), never by matching text.
import type { ThreadingView } from '../api';
import { neighbours, withSide, type Reading, type Ring, type Verdict } from './reading';

const VERBS: Record<string, string> = { hold: 'holds', free: 'frees', root: 'roots' };

export function subjectName(table: ThreadingView, id: string): string {
  return table.subjects.find((s) => s.id === id)?.name ?? id;
}

/** What the charm at place `i` does now, or null for an empty place. */
export function captionOf(table: ThreadingView, ring: Ring, reading: Reading, i: number): string | null {
  const charm = table.charms.find((c) => c.id === ring[i]);
  if (charm === undefined) return null;
  if (reading.quiet.includes(i)) return 'quiet';
  if (charm.kind === 'name') return charm.names === null ? null : `names ${subjectName(table, charm.names)}`;
  if (charm.kind === 'lead') return neighbours(ring, i, !table.everyday).some((j) => reading.quiet.includes(j)) ? 'quiets beside it' : 'quiets nothing';
  const verb = VERBS[charm.kind];
  if (verb === undefined) return null;
  const on = [...new Set(reading.acts.filter((a) => a.by === i).map((a) => subjectName(table, a.subject)))];
  return `${verb} ${on.length > 0 ? on.join(' and ') : 'nothing'}`;
}

const STATES: Record<Verdict, (name: string) => string> = {
  fast: (name) => `${name} held fast`,
  asked: (name) => `${name} held, by asking`,
  unheld: (name) => `${name} not held`,
  freed: (name) => `${name} freed`,
};

function capital(words: string): string {
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** The goal as the ring reads it now, and once it holds, whether the ring holds the case's side subject too (the side
 * effect, named before the tie-off as the burning names a herb that goes too). None for a knot without a guided First:
 * it is not told whether it is right, only the asker's miss line answers a tie-off that is not
 * (docs/decisions/principles.md, "A refused seal at the counter is the asker's to answer"). */
export function statusOf(table: ThreadingView, reading: Reading, guided: boolean): string | null {
  if (table.everyday && !guided) return null;
  const goal = capital(STATES[reading.verdict](subjectName(table, table.goal)));
  if (table.side === null || !table.holds.includes(reading.verdict)) return goal;
  const side = subjectName(table, table.side);
  return withSide(table, reading) ? `${goal}. The ring holds ${side} too.` : `${goal}. The ring leaves ${side} alone.`;
}

/** What a greyed "Tie off" still wants: the ring as threaded frees or leaves unheld the one it is for. Null while the
 * ring has an empty place, when it ties off, on a guided First (whose own words say what to do), for a knot (never
 * greyed), and for a verdict that has no line. */
export function missLine(table: ThreadingView, ring: Ring, reading: Reading, guided: boolean): string | null {
  if (guided || table.everyday || ring.some((c) => c === null) || table.holds.includes(reading.verdict)) return null;
  const name = subjectName(table, table.goal);
  if (reading.verdict === 'freed') return `As it's threaded, this ring frees ${name}. Tie off once it holds fast.`;
  if (reading.verdict === 'unheld') return `As it's threaded, nothing holds ${name}. Tie off once it holds fast.`;
  return null;
}

/** The guide's line once the step's charm is in hand and its place is the control that glows. */
export const PLACE_LINE = 'Put it on the glowing place.';

/** The goal line over the ring. */
export function goalOf(table: ThreadingView): string {
  return `Hold ${subjectName(table, table.goal)}.`;
}
