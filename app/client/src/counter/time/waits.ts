// The waits the calendar offers and what each would do. Which feasts and events can be waited for, their names, which days
// pass and what lapses are the API's. A wait the rules refuse now is never offered (decisions.md, "Every option works as
// worded").
import { getWaitable, type LedgerView, type LineView, type RingView, type WaitPreviewView } from '../../api';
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

/** The lines of what rides along on played days and goes unseen as the days pass, as the preview words them. */
export function passingText(passing: LineView[]): string[] {
  return passing.map((line) => line.spans.map((s) => s.text).join(''));
}

/** What lapses on the way, from the preview's `due`: a commission's villager and the day it was due, from the ledger it
 * names; a ring's name and its last day, from the wall. */
export function lapseText(preview: WaitPreviewView, ledger: LedgerView[], wall: RingView[] = []): string[] {
  return preview.due.map((due) => {
    const day = preview.days.find((d) => d.day === due.day);
    const when = day === undefined ? 'then' : dayText(day);
    if (due.kind === 'ring') return `${wall.find((r) => r.ring === due.ref)?.name ?? 'A keeping'} · gives way after ${when}`;
    return `${ledger.find((e) => e.visit === due.ref)?.villager.name ?? 'A commission'} · due ${when}`;
  });
}
