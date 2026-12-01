// The waits the calendar offers and what each would do. Which feasts and events can be waited for, their names, which days
// pass and what lapses are the API's. A wait the rules refuse now is never offered (decisions.md, "Every option works as
// worded").
import { getWaitable, type LedgerView, type WaitPreviewView } from '../../api';
import { dayText } from '../facts';

export interface Option {
  id: string;
  label: string;
  preview: WaitPreviewView;
}

/** The waits that can be had now, in the API's order; none when the api cannot be reached. */
export async function loadOptions(saveId: number, fetcher: typeof fetch = fetch): Promise<Option[]> {
  const got = await getWaitable(saveId, fetcher);
  if (!got.ok) return [];
  return got.value.flatMap((w): Option[] => (w.preview === null ? [] : [{ id: w.id, label: w.name, preview: w.preview }]));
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
