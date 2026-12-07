// The live reading of a ring as the player threads it, mirroring the server's ring rules
// (gotobeds_app/minigames/ring/rules.py) over the case's public table, so each step shows at once what every charm does
// now. It decides nothing: tying off is the `thread` command, and the server reads the ring again. Checked against
// readings the Python rules generate (test/threading/fixtures/readings.json).
import type { ThreadingView } from '../api';

/** The charm id at each place, or null while the place is empty. */
export type Ring = readonly (string | null)[];

export type Verdict = 'fast' | 'asked' | 'unheld' | 'freed';

/** The live charm at place `by` acting (`kind`: hold, free or root) on `subject`, named by the charm at `on`. */
export interface Act {
  by: number;
  on: number;
  subject: string;
  kind: string;
}

export interface SubjectReading {
  state: 'held' | 'freed' | 'unheld';
  /** Held, and every hold on it runs through a namer that asks. */
  asked: boolean;
  rooted: boolean;
}

export interface Reading {
  /** The places silenced by a lead beside them, in place order. */
  quiet: number[];
  acts: Act[];
  subjects: Record<string, SubjectReading>;
  /** The goal's reading. */
  verdict: Verdict;
}

const ACTORS = new Set(['hold', 'free', 'root']);

type Charm = ThreadingView['charms'][number];
/** What reading a cord needs of a case: its charms (a threading's or a releasing's table). */
export type Charms = Pick<ThreadingView, 'charms'>;

export function emptyRing(table: ThreadingView): Ring {
  return Array.from({ length: table.places }, () => null);
}

/** The occupied places either side of place `i` (none if `i` is empty); an open thread (`closed` false) has no place
 * beyond its ends, so a place at an end has one neighbour. */
export function neighbours(ring: Ring, i: number, closed = true): number[] {
  const n = ring.length;
  if (ring[i] === null) return [];
  const out: number[] = [];
  for (const j of closed ? [(i - 1 + n) % n, (i + 1) % n] : [i - 1, i + 1]) {
    if (j >= 0 && j < n && j !== i && ring[j] !== null && !out.includes(j)) out.push(j);
  }
  return out;
}

function charmAt(table: Charms, ring: Ring, i: number): Charm | null {
  const id = ring[i];
  return id === null || id === undefined ? null : (table.charms.find((c) => c.id === id) ?? null);
}

function quietOf(table: Charms, ring: Ring, closed: boolean): boolean[] {
  const kind = (i: number): string => charmAt(table, ring, i)?.kind ?? '';
  return ring.map((c, i) => c !== null && kind(i) !== 'lead' && neighbours(ring, i, closed).some((j) => kind(j) === 'lead'));
}

function actsOf(table: Charms, ring: Ring, quiet: boolean[], closed: boolean): Act[] {
  const out: Act[] = [];
  ring.forEach((_, i) => {
    const actor = charmAt(table, ring, i);
    if (actor === null || quiet[i] === true || !ACTORS.has(actor.kind)) return;
    for (const j of neighbours(ring, i, closed)) {
      const namer = charmAt(table, ring, j);
      if (quiet[j] !== true && namer !== null && namer.kind === 'name' && namer.names !== null) {
        out.push({ by: i, on: j, subject: namer.names, kind: actor.kind });
      }
    }
  });
  return out;
}

function subjectOf(table: Charms, ring: Ring, acts: Act[], subject: string): SubjectReading {
  const on = acts.filter((a) => a.subject === subject);
  const holds = on.filter((a) => a.kind === 'hold');
  const rooted = on.some((a) => a.kind === 'root');
  const state = on.some((a) => a.kind === 'free') && !rooted ? 'freed' : holds.length > 0 ? 'held' : 'unheld';
  const asked = state === 'held' && holds.every((a) => charmAt(table, ring, a.on)?.asks === true);
  return { state, asked, rooted };
}

function verdictOf(r: SubjectReading): Verdict {
  if (r.state !== 'held') return r.state;
  return r.asked ? 'asked' : 'fast';
}

/** The reading of any cord: the quiet places, every act and each subject's reading, as the server's `read_cord`. */
export function readCord(table: Charms, subjects: readonly string[], ring: Ring, closed = true): Omit<Reading, 'verdict'> {
  const quiet = quietOf(table, ring, closed);
  const acts = actsOf(table, ring, quiet, closed);
  const read: Record<string, SubjectReading> = {};
  for (const s of subjects) read[s] = subjectOf(table, ring, acts, s);
  return { quiet: quiet.flatMap((q, i) => (q ? [i] : [])), acts, subjects: read };
}

export function readingOf(table: ThreadingView, ring: Ring): Reading {
  const cord = readCord(table, table.subjects.map((s) => s.id), ring, !table.everyday);
  const goal = cord.subjects[table.goal] ?? { state: 'unheld', asked: false, rooted: false };
  return { ...cord, verdict: verdictOf(goal) };
}

/** The ring as read holds the case's side subject: tied off holding its goal, it wins with the side effect and its side
 * price (the server's `rules.with_side`). */
export function withSide(table: ThreadingView, reading: Reading): boolean {
  return table.side !== null && reading.subjects[table.side]?.state === 'held';
}
