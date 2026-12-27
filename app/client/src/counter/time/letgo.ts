// What ending the slot lets go, drawn from the API's preview: each beat still ahead by what letting it go does, each want
// let go for the rest of the day in the shop's line, the hours left unspent, and what lapses as the day turns. The page
// states what the preview says and works nothing out.
import type { AheadView, EndSlotPreviewView, LedgerView, StayView } from '../../api';
import { dayText, nightText, slotPhrase, type SlotFacts } from '../facts';
import { listed } from '../needs';
import { figure, plural, type Part } from '../figure';

function names(beat: AheadView): string {
  return beat.who.map((p) => p.name).join(' and ');
}

function aheadLine(beat: AheadView): string {
  if (beat.takes.length > 0) return `${names(beat)} collects the ${beat.takes.map((r) => r.name.toLowerCase()).join(' and the ')} and leaves.`;
  if (beat.effect === 'commission' && beat.due !== null) return `${names(beat)} leaves. The case goes to the wall as a commission, due ${dayText(beat.due)}.`;
  if (beat.effect === 'asks_nothing') return `${names(beat)} leaves, and you have asked nothing for the work.`;
  if (beat.effect === 'settles') return `${names(beat)} leaves, and the trade settles as they go.`;
  if (beat.kind === 'trade') return `${names(beat)} leaves without trading.`;
  return beat.kind === 'scene' ? `${names(beat)} leaves.` : `${names(beat)} leaves unserved.`;
}

function stayLine(stay: StayView): string {
  return `${stay.villager.name}'s commission lapses. ${stay.ring} stays with you until ${nightText(stay.until)}.`;
}

// A beat whose villager collects something as they go keeps its own line, seen or not.
const passedUnseen = (beat: AheadView): boolean => beat.effect === 'unseen' && beat.takes.length === 0;

/** One line for every beat the slot's end passes unseen: who each has in it (first names, once each, in queue order) and
 * whether any has no one. Null when none is passed. */
function unseenLine(preview: EndSlotPreviewView, slot: SlotFacts): string | null {
  const unseen = preview.ahead.filter((beat) => passedUnseen(beat));
  if (unseen.length === 0) return null;
  const first = [...new Set(unseen.flatMap((beat) => beat.who.map((p) => p.called)))];
  const shop = unseen.some((beat) => beat.who.length === 0);
  const when = slotPhrase(slot.id);
  const withWho = first.length === 0 ? '' : `with ${listed(first)}`;
  const where = first.length === 0 ? 'in the shop' : shop ? `${withWho}, and something in the shop` : withWho;
  return `There's more to ${when}${first.length > 0 && shop ? ',' : ''} ${where}. Ending now passes it by.`;
}

const STILL: Record<EndSlotPreviewView['due_today'][number]['how'], string> = {
  make: 'You could still make it now.', set_aside: 'It is on the shelf, and you could still set it aside.',
};

/** Each promise due today that could still be kept in this slot, with what would keep it; when they can't all be (the API's
 * `due_today_all`), each is only named and one line after them says so. */
function dueLines({ due_today: due, due_today_all: all }: EndSlotPreviewView): string[] {
  const lines = due.map((d) => `${d.villager.called}'s ${d.remedy.name.toLowerCase()} is due today.${all ? ` ${STILL[d.how]}` : ''}`);
  if (all) return lines;
  return [...lines, due.length === 2 ? 'You could still keep one of these promises now, but not both.' : 'You could still keep some of these promises now, but not all of them.'];
}

export function letGoLines(preview: EndSlotPreviewView, slot: SlotFacts): Part[] {
  const lines: Part[] = dueLines(preview);
  lines.push(...preview.ahead.filter((beat) => !passedUnseen(beat)).map(aheadLine));
  if (preview.ahead.length === 0 && preview.cart === null) lines.push('No one is at the counter.');
  lines.push(...preview.stays.map(stayLine));
  const unseen = unseenLine(preview, slot);
  if (unseen !== null) lines.push(unseen);
  if (preview.cart !== null) lines.push(preview.cart.spans.map((s) => s.text).join(''), ...preview.cart_last.map((line) => line.spans.map((s) => s.text).join('')));
  lines.push(...preview.wants.map((line) => line.spans.map((s) => s.text).join('')));
  const hours = preview.hours_unspent;
  if (hours > 0) lines.push(figure(`${hours} h unspent`, `${plural(hours, 'hour')} ${hours === 1 ? 'goes' : 'go'} unspent`));
  if (preview.next_slot === 'morning' && preview.skip_line === null) lines.push('The day ends and the next begins.');
  return lines;
}

/** What a lapsing commission promised, by the name the API gives it, with its separator; empty for a plain commission. */
export function promisedText(entry: LedgerView): string {
  return entry.promise === null ? '' : `${entry.promise.phrase} · `;
}

/** One thing that lapses: its line, and under it the server's line for a cart that missed the ingredient it was owed. */
export interface Lapse { line: string; under: string | null; ring?: true }

/** What lapses as the day turns: the villager and the day the commission was due (with the cart line it carries, whole),
 * each object whose stay ends and the night it could last be called, then each ring that gives way and its last day. */
export function lapseLines(preview: EndSlotPreviewView): Lapse[] {
  return [...preview.lapses.map((entry) => ({ line: `${entry.villager.name} · ${promisedText(entry)}due ${dayText(entry.due)}`,
      under: entry.cart_missed === null ? null : entry.cart_missed.line.spans.map((s) => s.text).join('') })),
    ...preview.stays_gone.map((stay) => ({ line: `${stay.ring} · can't be called back after ${nightText(stay.until)}`, under: null })),
    ...preview.gives_way.flatMap((ring) => (ring.holds_through === null ? [] : [{ line: `${ring.name} · gives way after ${dayText(ring.holds_through)}`, under: ring.gives_way, ring: true }]))];
}
