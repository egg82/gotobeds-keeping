// The live reading in words: beside each layer what it calls now, the line saying who would come, the goal, and whether
// sealing answers the calling. Each phrase is picked by a field (a call's subjects, `gentle`, `far`; a subject's `fen`),
// never by matching text.
import type { BottleView } from '../api';
import type { Call, Reading } from './reading';

function nameOf(table: BottleView, id: string): string {
  return table.subjects.find((s) => s.id === id)?.name ?? id;
}

/** A subject's name is authored as it reads inside a sentence ("the drowned", "Jory"); a line that starts with one
 * capitalises it. */
function capital(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function listed(names: string[]): string {
  return names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`;
}

function names(table: BottleView, ids: string[]): string {
  return listed(ids.map((id) => nameOf(table, id)));
}

function mood(gentle: boolean): string {
  return gentle ? 'gentle' : 'angry';
}

/** What layer `i` makes now: "calls the drowned, angry", "opens the way into the fen", or "does nothing". */
export function captionOf(table: BottleView, reading: Reading, i: number): string {
  const call: Call | null = reading.calls[i] ?? null;
  if (call === null) return 'does nothing';
  if (call.who.length === 0) return call.far ? 'opens the way into the fen' : 'calls no one';
  return `calls ${names(table, call.who)}, ${mood(call.gentle)}`;
}

/** Who the bottle would bring as it stands: the bottle's live reading in a line. */
export function comesOf(table: BottleView, reading: Reading): string {
  const top = reading.calls.length > 0 ? reading.calls[reading.calls.length - 1] ?? null : null;
  const left = top === null ? [] : top.who.filter((s) => !reading.comes.includes(s));
  const stay = left.length === 0 ? '' : ` ${capital(names(table, left))} ${left.length === 1 ? 'stays' : 'stay'} in the fen.`;
  if (reading.comes.length === 0) return top === null || top.who.length === 0 ? 'Nothing comes. The bottle is only a bottle.' : `Nothing comes.${stay}`;
  const verb = reading.comes.length === 1 ? 'comes' : 'come';
  return `${capital(names(table, reading.comes))} ${verb}, ${mood(reading.gentle)}.${stay}`;
}

/** The goal line over the bottle: "Jory comes alone, gentle." or "Jory and Lettice come, angry, and no one else." */
export function goalOf(table: BottleView): string {
  const who = capital(names(table, table.comes));
  return table.comes.length === 1 ? `${who} comes alone, ${mood(table.gentle)}.` : `${who} come, ${mood(table.gentle)}, and no one else.`;
}

/** The reading's verdict in a line: what sealing the bottle as it stands would do. */
export function statusOf(reading: Reading): string {
  return reading.status === 'answered' ? 'Sealing this bottle answers the calling.' : 'Not what the calling asks for yet.';
}
