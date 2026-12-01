// The live reading of a releasing as the player pencils charms off, mirroring the server's unthreading rules
// (gotobeds_app/minigames/ring/unthread/rules.py) over the case's public table: the cord closes up behind each charm
// taken off, and each subject's fate settles for good the first time the cord stops holding it; a subject an earlier
// releasing freed (`settled`) starts freed. It decides nothing:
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

function cordOf(table: UnthreadingView, left: number[]): Omit<Reading, 'fates' | 'status' | 'left'> {
  const ring = left.map((i) => table.charms[i]?.id ?? null);
  const read = readCord(table, table.subjects.map((s) => s.id), ring);
  const at = (i: number): number => left[i] ?? i;
  return {
    quiet: read.quiet.map(at),
    acts: read.acts.map((a) => ({ ...a, by: at(a.by), on: at(a.on) })),
    subjects: read.subjects,
  };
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
  let left = table.charms.map((_, i) => i);
  const fates: Record<string, Fate> = Object.fromEntries(table.settled.map((s) => [s, 'freed' as const]));
  let cord = cordOf(table, left);
  settle(fates, cord.subjects);
  for (const charm of plan) {
    left = left.filter((i) => table.charms[i]?.id !== charm);
    cord = cordOf(table, left);
    settle(fates, cord.subjects);
  }
  return { left, ...cord, fates, status: statusOf(table, fates) };
}
