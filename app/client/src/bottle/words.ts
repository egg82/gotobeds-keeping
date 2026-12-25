// The live reading in words: beside each layer what it calls now, the line saying who would come, the goal, and whether
// sealing answers the calling. An everyday bottle (the table's `everyday`) reads what it catches instead, in folk words.
// Each phrase is picked by a field (a call's subjects, `gentle`, `far`; a subject's `fen`), never by matching text.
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

/** What layer `i` makes now: "calls the drowned, angry", "opens the way into the fen", or "does nothing"; in an
 * everyday bottle "catches the damp, angry" or "catches nothing". */
export function captionOf(table: BottleView, reading: Reading, i: number): string {
  const call: Call | null = reading.calls[i] ?? null;
  if (call === null) return 'does nothing';
  if (table.everyday) return call.who.length === 0 ? 'catches nothing' : `catches ${names(table, call.who)}, ${mood(call.gentle)}`;
  if (call.who.length === 0) return call.far ? 'opens the way into the fen' : 'calls no one';
  return `calls ${names(table, call.who)}, ${mood(call.gentle)}`;
}

/** An everyday bottle's live reading: what it would catch as it stands. */
function catchesOf(table: BottleView, reading: Reading): string {
  if (reading.comes.length === 0) return 'It catches nothing. The crock is only a crock.';
  return `It catches ${names(table, reading.comes)}, ${mood(reading.gentle)}.`;
}

/** Who the bottle would bring as it stands: the bottle's live reading in a line. */
export function comesOf(table: BottleView, reading: Reading): string {
  if (table.everyday) return catchesOf(table, reading);
  const top = reading.calls.length > 0 ? reading.calls[reading.calls.length - 1] ?? null : null;
  const left = top === null ? [] : top.who.filter((s) => !reading.comes.includes(s));
  const stay = left.length === 0 ? '' : ` ${capital(names(table, left))} ${left.length === 1 ? 'stays' : 'stay'} in the fen.`;
  if (reading.comes.length === 0) return top === null || top.who.length === 0 ? 'Nothing comes. The bottle is only a bottle.' : `Nothing comes.${stay}`;
  const verb = reading.comes.length === 1 ? 'comes' : 'come';
  return `${capital(names(table, reading.comes))} ${verb}, ${mood(reading.gentle)}.${stay}`;
}

/** The goal line over the bottle: "Jory comes alone, gentle." or "Jory and Lettice come, angry, and no one else." An
 * everyday bottle's: "Catch band and nothing else, gentle." or "Catch band and the fever air, and nothing else, gentle." */
export function goalOf(table: BottleView): string {
  if (table.everyday) return `Catch ${names(table, table.comes)}${table.comes.length > 1 ? ',' : ''} and nothing else, ${mood(table.gentle)}.`;
  const who = capital(names(table, table.comes));
  return table.comes.length === 1 ? `${who} comes alone, ${mood(table.gentle)}.` : `${who} come, ${mood(table.gentle)}, and no one else.`;
}

/** The reading's verdict in a line: what sealing the bottle as it stands would do. None for a folk bottle without a guided
 * First: it is not told whether it is right, only the asker's miss line answers a seal that is not
 * (docs/decisions/principles.md, "A refused seal at the counter is the asker's to answer"). `missing` names a layer
 * the shop has none of, which the seal would be refused for. */
export function statusOf(table: BottleView, reading: Reading, guided: boolean, missing: string | null = null): string | null {
  if (missing !== null) return `There is no ${missing} in stock to seal it with.`;
  if (table.everyday) {
    if (!guided) return null;
    return reading.status === 'answered' ? 'Seal it now and it is made up the way folk make it.' : 'That is not how folk make it yet.';
  }
  return reading.status === 'answered' ? 'Seal it now and the call takes hold.' : 'Not what the calling asks for yet.';
}
