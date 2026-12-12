// What ending the slot lets go, drawn from the API's preview: each beat still ahead by what letting it go does, each want
// let go for the rest of the day in the shop's line, the hours left unspent, and what lapses as the day turns. The page
// states what the preview says and works nothing out.
import type { AheadView, EndSlotPreviewView, StayView } from '../../api';
import { dayText, nightText } from '../facts';
import { figure, plural, type Part } from '../figure';

function names(beat: AheadView): string {
  return beat.who.map((p) => p.name).join(' and ');
}

function aheadLine(beat: AheadView): string {
  if (beat.takes.length > 0) return `${names(beat)} collects the ${beat.takes.map((r) => r.name.toLowerCase()).join(' and the ')} and leaves.`;
  if (beat.effect === 'commission' && beat.due !== null) return `${names(beat)} leaves. The case goes to the wall as a commission, due ${dayText(beat.due)}.`;
  if (beat.effect === 'asks_nothing') return `${names(beat)} leaves, and you have asked nothing for the work.`;
  if (beat.effect === 'settles') return `${names(beat)} leaves, and the trade settles as they go.`;
  if (beat.effect === 'unseen') return beat.who.length === 0 ? 'The scene goes unread.' : `The scene with ${names(beat)} goes unread.`;
  if (beat.kind === 'trade') return `${names(beat)} leaves without trading.`;
  return beat.kind === 'scene' ? `${names(beat)} leaves.` : `${names(beat)} leaves unserved.`;
}

function stayLine(stay: StayView): string {
  return `${stay.villager.name}'s commission lapses. ${stay.ring} stays with you until ${nightText(stay.until)}.`;
}

export function letGoLines(preview: EndSlotPreviewView): Part[] {
  const lines: Part[] = preview.ahead.map(aheadLine);
  if (lines.length === 0 && preview.cart === null) lines.push('No one is at the counter.');
  lines.push(...preview.stays.map(stayLine));
  if (preview.cart !== null) lines.push(preview.cart.spans.map((s) => s.text).join(''));
  lines.push(...preview.wants.map((line) => line.spans.map((s) => s.text).join('')));
  const hours = preview.hours_unspent;
  if (hours > 0) lines.push(figure(`${hours} h unspent`, `${plural(hours, 'hour')} ${hours === 1 ? 'goes' : 'go'} unspent`));
  if (preview.next_slot === 'morning' && preview.skip_line === null) lines.push('The day ends and the next begins.');
  return lines;
}

/** One thing that lapses: its line, and under it the server's line for a cart that missed the ingredient it was owed. */
export interface Lapse { line: string; under: string | null }

/** What lapses as the day turns: the villager and the day the commission was due (with the cart line it carries, whole),
 * each object whose stay ends and the night it could last be called, then each ring that gives way and its last day. */
export function lapseLines(preview: EndSlotPreviewView): Lapse[] {
  return [...preview.lapses.map((entry) => ({ line: `${entry.villager.name} · due ${dayText(entry.due)}`,
      under: entry.cart_missed === null ? null : entry.cart_missed.line.spans.map((s) => s.text).join('') })),
    ...preview.stays_gone.map((stay) => ({ line: `${stay.ring} · can't be called back after ${nightText(stay.until)}`, under: null })),
    ...preview.gives_way.flatMap((ring) => (ring.holds_through === null ? [] : [{ line: `${ring.name} · gives way after ${dayText(ring.holds_through)}`, under: null }]))];
}
