// The waits the calendar offers and what each would do. Which days pass and what lapses are the API's preview, drawn
// as it came; the page only knows the ids it may ask about and keeps a wait it was refused out of reach.
import { getWaitPreview, type WaitPreviewView } from '../../api';
import { dayText } from '../facts';
import type { LedgerView } from '../../api';

/** The village events a wait can run to, by the id the calendar knows them by. */
export const WAITS: ReadonlyArray<{ id: string; label: string }> = [
  { id: 'carter', label: 'The carter' },
  { id: 'cobb', label: 'Cobb' },
  { id: 'chalk', label: 'The chalk' },
];

/** `preview` is null when the rules refuse the wait now (or the api could not say): it cannot be offered. */
export interface Option {
  id: string;
  label: string;
  preview: WaitPreviewView | null;
}

export async function loadOptions(saveId: number, fetcher: typeof fetch = fetch): Promise<Option[]> {
  return Promise.all(WAITS.map(async (wait): Promise<Option> => {
    const got = await getWaitPreview(saveId, wait.id, fetcher);
    return { ...wait, preview: got.kind === 'ok' ? got.preview : null };
  }));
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
