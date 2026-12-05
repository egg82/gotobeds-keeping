// Where the player is reading at the counter, as the server keeps it (`PlaceView`): the counter draws its talk from the
// place and tells the server each time the reading moves, so leaving to the menu and coming back draws the same thing.
import { putPlace, type Answer, type PlaceView, type Screen } from '../../api';
import { daysLine } from '../time/passing';
import type { Item } from './talk';

/** The start of a beat at log length `after`: nothing said, the first line, no pages open, no screen open. */
export function startPlace(after: number): PlaceView {
  return { after, said: [], passed: [], index: 0, pages: false, note: null, screens: [] };
}

/** The place read beside a state at log length `after`; the start of the beat when it could not be read or belongs to
 * another log length (a command landed between the two reads). */
export function placeAt(after: number, found: Answer<PlaceView>): PlaceView {
  return found.ok && found.value.after === after ? found.value : startPlace(after);
}

/** What the slip reads before the beat's own lines: what the command said, and when days passed with no shop line of
 * their own, the shop's line for them (`time/passing.ts`). */
export function repliesOf(place: PlaceView): Item[] {
  const days = daysLine(place);
  return [...place.said, ...(days === null ? [] : [{ line: days, people: [] }])];
}

type Write = { saveId: number; after: number; index: number; pages: boolean; screens: Screen[] };

let sending: Promise<void> | null = null;
let next: Write | null = null;

async function drain(fetcher: typeof fetch): Promise<void> {
  while (next !== null) {
    const write = next;
    next = null;
    await putPlace(write.saveId, { after: write.after, index: write.index, pages: write.pages, screens: write.screens }, fetcher);
  }
  sending = null;
}

/** Tells the server where the reading stands. One write is in flight at a time and only the newest waiting one follows
 * it, so a run of taps sends at most two; the server keeps the last. */
export function keepPlace(saveId: number, place: PlaceView, fetcher: typeof fetch = fetch): void {
  next = { saveId, after: place.after, index: place.index, pages: place.pages, screens: place.screens };
  sending ??= drain(fetcher);
}

/** Resolves once every place written so far has reached the server: a load waits on it, so it reads the newest. */
export function placeKept(): Promise<void> {
  return sending ?? Promise.resolve();
}
