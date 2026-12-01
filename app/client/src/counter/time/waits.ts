// The waits the calendar offers and what each would do. Which feasts and events can be waited for, their names, which days
// pass and what lapses are the API's; the page draws them as they came and keeps a wait it was refused out of reach.
import { getWaitable, type LedgerView, type WaitPreviewView } from '../../api';
import { dayText } from '../facts';

/** `preview` is null when the rules refuse the wait now: it cannot be offered. */
export interface Option {
  id: string;
  label: string;
  preview: WaitPreviewView | null;
}

/** The feasts and events as the API lists them, the waits that can be had first; none when the api cannot be reached. */
export async function loadOptions(saveId: number, fetcher: typeof fetch = fetch): Promise<Option[]> {
  const got = await getWaitable(saveId, fetcher);
  if (!got.ok) return [];
  const options = got.value.map((w): Option => ({ id: w.id, label: w.name, preview: w.preview }));
  return [...options.filter((o) => o.preview !== null), ...options.filter((o) => o.preview === null)];
}

/** The days a wait passes, as the calendar names them. */
export function passText(preview: WaitPreviewView): string[] {
  return preview.days.map(dayText);
}

/** What lapses on the way: the villager and the day it was due, from the preview's `due` and the ledger it names. */
export function lapseText(preview: WaitPreviewView, ledger: LedgerView[]): string[] {
  return preview.due.map((due) => {
    const entry = ledger.find((e) => e.visit === due.ref);
    const day = preview.days.find((d) => d.day === due.day);
    return `${entry?.villager.name ?? 'A commission'} · due ${day === undefined ? 'then' : dayText(day)}`;
  });
}
