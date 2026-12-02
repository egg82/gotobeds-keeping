// The live reading in words: under each charm what it does on the pencilled cord (or which it was to come off), each
// subject's state against the goal, and the sleep the plan pencils. Each phrase is picked by a field (a charm's `kind`,
// a subject's fate, the case's `frees`), never by matching text.
import type { UnthreadingView } from '../api';
import type { Plan, Reading } from './reading';

const VERBS: Record<string, string> = { hold: 'holds', free: 'frees', root: 'roots' };

function subjectName(table: UnthreadingView, id: string): string {
  return table.subjects.find((s) => s.id === id)?.name ?? id;
}

/** A subject's name is authored as it reads inside a sentence ("her nights", "Maud"); a line that starts with one capitalises it. */
function capital(name: string): string {
  return name.charAt(0).toUpperCase() + name.slice(1);
}

/** What the charm at place `i` does now on the closed-up cord, "off 2" for the second one pencilled off, "gone" for one
 * an earlier releasing took off or freed, and "not tonight" for another visit's. */
export function captionOf(table: UnthreadingView, plan: Plan, reading: Reading, i: number): string {
  const charm = table.charms[i];
  if (charm === undefined) return '';
  if (table.gone.includes(charm.id)) return 'gone';
  if (table.inert.includes(charm.id)) return 'not tonight';
  const off = plan.indexOf(charm.id);
  if (off >= 0) return `off ${off + 1}`;
  if (reading.quiet.includes(i)) return 'quiet';
  if (charm.kind === 'name') return charm.names === null ? '' : `names ${subjectName(table, charm.names)}`;
  if (charm.kind === 'lead') return quietens(reading, i) ? 'quiets beside it' : 'quiets nothing';
  const verb = VERBS[charm.kind] ?? '';
  const on = [...new Set(reading.acts.filter((a) => a.by === i).map((a) => subjectName(table, a.subject)))];
  return `${verb} ${on.length > 0 ? on.join(' and ') : 'nothing'}`;
}

function quietens(reading: Reading, i: number): boolean {
  const k = reading.left.indexOf(i);
  const n = reading.left.length;
  const sides = n < 2 ? [] : [reading.left[(k - 1 + n) % n], reading.left[(k + 1) % n]];
  return sides.some((j) => j !== undefined && j !== i && reading.quiet.includes(j));
}

export interface SubjectLine {
  id: string;
  name: string;
  /** "free" for a subject the releasing is for, "keep" for one that must stay held. */
  aim: 'free' | 'keep';
  /** How it stands on the pencilled cord: "held", "freed" or "lost"; the last two for good. */
  now: 'held' | 'freed' | 'lost';
  /** It stands where the aim wants it, or still can. */
  fine: boolean;
  /** An earlier releasing on this keeping freed it (`settled`): met before tonight's plan starts. */
  before: boolean;
}

export function subjectLines(table: UnthreadingView, reading: Reading): SubjectLine[] {
  return table.subjects.map((s) => {
    const aim = table.frees.includes(s.id) ? 'free' : 'keep';
    const now = reading.fates[s.id] ?? 'held';
    return { id: s.id, name: capital(s.name), aim, now, fine: aim === 'free' ? now !== 'lost' : now === 'held',
      before: table.settled.includes(s.id) };
  });
}

/** The goal line over the ring: "Free the harvest supper." or "Free the wedding morning. Keep the others." */
export function goalOf(table: UnthreadingView): string {
  const frees = table.frees.map((id) => subjectName(table, id)).join(' and ');
  return table.frees.length < table.subjects.length ? `Free ${frees}. Keep the others.` : `Free ${frees}.`;
}

/** The reading's verdict in a line: what unthreading the plan would do. */
export function statusOf(reading: Reading): string {
  if (reading.status === 'released') return 'Unthreading this plan releases it.';
  if (reading.status === 'spoiled') return 'This plan spoils the keeping. Undo, or start again.';
  return Object.values(reading.fates).includes('freed') ? 'Not all of it is freed yet.' : 'Nothing is freed yet.';
}

/** "Reg comes back in the afternoon.": who the slept-through morning would have brought; empty when nobody. */
export function laterText(names: string[]): string {
  if (names.length === 0) return '';
  const who = names.length === 1 ? names[0] : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`;
  return `${who} ${names.length === 1 ? 'comes' : 'come'} back in the afternoon.`;
}
