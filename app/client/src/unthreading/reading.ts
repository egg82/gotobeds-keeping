// The live reading of a releasing as the player pencils charms off, mirroring the server's unthreading rules
// (gotobeds_app/minigames/ring/unthread/rules.py) over the case's public table: the cord closes up behind each charm
// taken off, and each subject's fate settles for good the first time the cord stops holding it; a subject an earlier
// releasing freed (`settled`) starts freed. Only the charms in play act: a `gone` charm is off the cord, and an `inert`
// one stays on it as an empty place would, while a subject only inert charms name stays held. It decides nothing:
// unthreading is the `unthread` command, and the server reads the plan again. Checked against readings the Python rules
// generate (test/unthreading/fixtures/readings.json).
import type { UnthreadingView } from '../api';
import { readCord, type Act, type SubjectReading } from '../threading/reading';

/** The charm ids pencilled off, in the order taken. */
export type Plan = readonly string[];
export type Fate = 'freed' | 'lost';
export type Status = 'open' | 'released' | 'spoiled';

export interface Reading {
  /** The places still on the cord, in cord order; places keep their numbers on the whole cord. */
  left: number[];
  quiet: number[];
  acts: Act[];
  subjects: Record<string, SubjectReading>;
  /** Each settled subject's fate; a subject still held is absent. */
  fates: Record<string, Fate>;
  status: Status;
}

const HELD: SubjectReading = { state: 'held', asked: false, rooted: false };

function cordOf(table: UnthreadingView, left: number[], read: string[]): Omit<Reading, 'fates' | 'status' | 'left'> {
  const ring = left.map((i) => {
    const id = table.charms[i]?.id;
    return id === undefined || table.inert.includes(id) ? null : id;
  });
  const cord = readCord(table, read, ring);
  const at = (i: number): number => left[i] ?? i;
  return {
    quiet: cord.quiet.map(at),
    acts: cord.acts.map((a) => ({ ...a, by: at(a.by), on: at(a.on) })),
    subjects: Object.fromEntries(table.subjects.map((s) => [s.id, cord.subjects[s.id] ?? HELD])),
  };
}

/** The subjects the reading reads: all but those only inert charms on the cord name. */
function readOf(table: UnthreadingView, left: number[]): string[] {
  const named = left.flatMap((i) => {
    const c = table.charms[i];
    return c === undefined || c.names === null ? [] : [{ live: !table.inert.includes(c.id), names: c.names }];
  });
  const out = new Set(named.filter((n) => !n.live).map((n) => n.names));
  for (const n of named) if (n.live) out.delete(n.names);
  return table.subjects.map((s) => s.id).filter((s) => !out.has(s));
}

function settle(fates: Record<string, Fate>, subjects: Record<string, SubjectReading>): void {
  for (const [s, r] of Object.entries(subjects)) {
    if (fates[s] === undefined && r.state !== 'held') fates[s] = r.state === 'freed' ? 'freed' : 'lost';
  }
}

function statusOf(table: UnthreadingView, fates: Record<string, Fate>): Status {
  const kept = table.subjects.filter((s) => !table.frees.includes(s.id));
  if (table.frees.some((s) => fates[s] === 'lost') || kept.some((s) => fates[s.id] !== undefined)) return 'spoiled';
  return table.frees.every((s) => fates[s] === 'freed') ? 'released' : 'open';
}

export function readingOf(table: UnthreadingView, plan: Plan): Reading {
  let left = table.charms.flatMap((c, i) => (table.gone.includes(c.id) ? [] : [i]));
  const read = readOf(table, left);
  const fates: Record<string, Fate> = Object.fromEntries(table.settled.map((s) => [s, 'freed' as const]));
  let cord = cordOf(table, left, read);
  settle(fates, cord.subjects);
  for (const charm of plan) {
    left = left.filter((i) => table.charms[i]?.id !== charm);
    cord = cordOf(table, left, read);
    settle(fates, cord.subjects);
  }
  return { left, ...cord, fates, status: statusOf(table, fates) };
}

/** The charms in play, in cord order: neither gone nor another visit's. */
export function liveOf(table: UnthreadingView): string[] {
  return table.charms.map((c) => c.id).filter((id) => !table.gone.includes(id) && !table.inert.includes(id));
}
