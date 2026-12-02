// The live reading in words: under each herb what the pencilled fire does to it, the goal, the verdict, and what lighting
// costs, naming the labels that go blank in the order the server spends them (the listing's `blanks`). Each phrase is
// picked by a field (a herb's `kind`, the plan, the reading's `status`, the case's `burn`, `spare` and `wish`), never by
// matching text.
import type { ForgettingView } from '../api';
import { figure, plural, type Part } from '../counter/figure';
import type { Plan, Reading } from './reading';

function memoryOf(table: ForgettingView, id: string): string {
  const herb = table.herbs.find((h) => h.id === id);
  return herb?.memory ?? herb?.short ?? id;
}

function capital(words: string): string {
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function listed(parts: string[]): string {
  return parts.length < 2 ? (parts[0] ?? '') : `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}`;
}

/** What the plan does to one herb, in a word or two: "lit · burns", "burns", "wet · kept", "kept", "never burns". */
export function captionOf(table: ForgettingView, plan: Plan, reading: Reading, id: string): string {
  const wet = plan.wet === id;
  const lit = plan.light === id;
  if (reading.status === 'unlit') return table.herbs.find((h) => h.id === id)?.kind === 'moss' ? 'never burns' : wet ? 'wet' : '';
  if (reading.status === 'smoulders') return lit ? "won't catch" : wet ? 'wet' : '';
  if (reading.burnt.includes(id)) return lit ? 'lit · burns' : 'burns';
  return wet ? 'wet · kept' : 'kept';
}

/** The goal over the bundle: "Forget barring the door against him. Keep her boy's name." */
export function goalOf(table: ForgettingView): string {
  const forget = `Forget ${listed(table.burn.map((id) => memoryOf(table, id)))}.`;
  const keep = table.spare.length > 0 ? ` Keep ${listed(table.spare.map((id) => memoryOf(table, id)))}.` : '';
  const wish = table.wish !== null ? ` Keep ${memoryOf(table, table.wish)} if you can.` : '';
  return forget + keep + wish;
}

/** The reading's verdict in a line: what lighting the plan would do. */
export function statusOf(table: ForgettingView, reading: Reading): string {
  switch (reading.status) {
    case 'unlit': return 'Nothing is lit yet.';
    case 'smoulders': return "It won't catch: moss and a wetted herb never burn.";
    case 'spoiled': {
      const lost = table.spare.filter((s) => reading.burnt.includes(s)).map((s) => memoryOf(table, s));
      return `${capital(listed(lost))} would burn.`;
    }
    case 'short': {
      const left = table.burn.filter((b) => !reading.burnt.includes(b)).map((b) => memoryOf(table, b));
      return `${capital(listed(left))} would stay.`;
    }
    case 'forgotten': {
      const wish = table.wish === null ? '' : reading.verdict === 'wish_kept'
        ? ` ${capital(memoryOf(table, table.wish))} is kept.` : ` ${capital(memoryOf(table, table.wish))} goes too.`;
      return `Lighting this forgets ${listed(table.burn.map((b) => memoryOf(table, b)))}.${wish}`;
    }
  }
}

/** What lighting the pencilled plan costs: a memory of your own per herb burnt, naming the labels that go blank, the
 * first of `blanks` (the listing's, the order the server spends them). */
export function priceOf(burnt: number, blanks: string[]): Part[] {
  if (burnt === 0) return ['A memory of your own goes for each herb that burns'];
  const cost = figure(`−${plural(burnt, 'memory', 'memories')}`, `Costs ${plural(burnt, 'memory', 'memories')}`);
  if (burnt > blanks.length) return [cost, figure(String(blanks.length), `You have only ${blanks.length} to give`, 'Have')];
  const names = listed(blanks.slice(0, burnt));
  return [cost, burnt === 1 ? `The label on ${names} goes blank` : `The labels on ${names} go blank`];
}
