// What ending the slot lets go, read from the counter the state came back with. The api has no preview for it, so this
// only says what the beat at the counter and the slot's hours already show.
import type { Counter } from '../facts';

function names(counter: Counter): string {
  return (counter.visit?.who ?? []).map((p) => p.name).join(' and ');
}

export function letGoLines(counter: Counter): string[] {
  const lines: string[] = [];
  const visit = counter.visit;
  if (visit === null) lines.push('No one is at the counter.');
  else if (visit.kind === 'diagnosis') lines.push(`${names(counter)} leaves. The case goes to the wall as a commission.`);
  else if (visit.kind === 'trade') lines.push(`${names(counter)} leaves, and the trade goes with them.`);
  else lines.push(`The scene with ${names(counter)} goes unread.`);
  const hours = counter.slot.hoursLeft;
  if (!counter.slot.closed && hours > 0) lines.push(`${hours} ${hours === 1 ? 'hour goes' : 'hours go'} unspent.`);
  if (counter.slot.id === 'night') lines.push('The day ends and the next begins.');
  return lines;
}
