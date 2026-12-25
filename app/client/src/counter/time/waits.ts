// The waits the calendar offers: the day each lands on, and for the one opened what it would do. Which feasts and events can be waited for, their names, which days
// pass and what lapses are the API's. A wait the rules refuse now is never offered (docs/decisions/principles.md,
// "Every option works as worded, and none is offered twice").
import { getWaitable, getWaitPreview, type DayView, type LedgerView, type LineView, type RingView, type WaitPreviewView } from '../../api';
import { dayText } from '../facts';
import { promisedText, type Lapse } from './letgo';

export interface Option {
  id: string;
  label: string;
  arrives: DayView;
  slot: string;
}

/** An option opened: what waiting for it passes and what lapses. */
export interface Detail {
  id: string;
  label: string;
  preview: WaitPreviewView;
}

/** The waits that can be had now, in the API's order; none when the api cannot be reached, and `unread` is told. */
export async function loadOptions(saveId: number, fetcher: typeof fetch = fetch, unread: () => void = () => {}): Promise<Option[]> {
  const got = await getWaitable(saveId, fetcher);
  if (!got.ok) return unread(), [];
  return got.value.flatMap((w): Option[] => (w.arrives === null || w.slot === null ? [] : [{ id: w.id, label: w.name, arrives: w.arrives, slot: w.slot }]));
}

/** The preview of the one option opened, as the API has it now; null when it cannot be had. */
export async function loadDetail(saveId: number, option: Option, fetcher: typeof fetch = fetch): Promise<Detail | null> {
  const got = await getWaitPreview(saveId, option.id, fetcher);
  return got.ok ? { id: option.id, label: option.label, preview: got.value } : null;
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
export function lapseText(preview: WaitPreviewView, ledger: LedgerView[], wall: RingView[] = []): Lapse[] {
  return preview.due.map((due) => {
    const day = preview.days.find((d) => d.day === due.day);
    const when = day === undefined ? 'then' : dayText(day);
    if (due.kind === 'ring') {
      const ring = wall.find((r) => r.ring === due.ref);
      return { line: `${ring?.name ?? 'A keeping'} · gives way after ${when}`, under: ring?.gives_way ?? null, ring: true };
    }
    const entry = ledger.find((e) => e.visit === due.ref);
    return { line: `${entry?.villager.name ?? 'A commission'} · ${entry === undefined ? '' : promisedText(entry)}due ${when}`, under: null };
  });
}
