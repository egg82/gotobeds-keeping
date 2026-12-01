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

export function emptyRing(table: ThreadingView): Ring {
  return Array.from({ length: table.places }, () => null);
}

/** The occupied places either side of place `i` (none if `i` is empty). */
export function neighbours(ring: Ring, i: number): number[] {
  const n = ring.length;
  if (ring[i] === null) return [];
  const out: number[] = [];
  for (const j of [(i - 1 + n) % n, (i + 1) % n]) {
    if (j !== i && ring[j] !== null && !out.includes(j)) out.push(j);
  }
  return out;
}

function charmAt(table: ThreadingView, ring: Ring, i: number): Charm | null {
  const id = ring[i];
  return id === null || id === undefined ? null : (table.charms.find((c) => c.id === id) ?? null);
}

function quietOf(table: ThreadingView, ring: Ring): boolean[] {
  const kind = (i: number): string => charmAt(table, ring, i)?.kind ?? '';
  return ring.map((c, i) => c !== null && kind(i) !== 'lead' && neighbours(ring, i).some((j) => kind(j) === 'lead'));
}

function actsOf(table: ThreadingView, ring: Ring, quiet: boolean[]): Act[] {
  const out: Act[] = [];
  ring.forEach((_, i) => {
    const actor = charmAt(table, ring, i);
    if (actor === null || quiet[i] === true || !ACTORS.has(actor.kind)) return;
    for (const j of neighbours(ring, i)) {
      const namer = charmAt(table, ring, j);
      if (quiet[j] !== true && namer !== null && namer.kind === 'name' && namer.names !== null) {
        out.push({ by: i, on: j, subject: namer.names, kind: actor.kind });
      }
    }
  });
  return out;
}

function subjectOf(table: ThreadingView, ring: Ring, acts: Act[], subject: string): SubjectReading {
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

export function readingOf(table: ThreadingView, ring: Ring): Reading {
  const quiet = quietOf(table, ring);
  const acts = actsOf(table, ring, quiet);
  const subjects: Record<string, SubjectReading> = {};
  for (const s of table.subjects) subjects[s.id] = subjectOf(table, ring, acts, s.id);
  const goal = subjects[table.goal] ?? { state: 'unheld', asked: false, rooted: false };
  return { quiet: quiet.flatMap((q, i) => (q ? [i] : [])), acts, subjects, verdict: verdictOf(goal) };
}
