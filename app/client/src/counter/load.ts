// What the counter shows on the way in: the browser's newest save, none yet, or a shop that cannot be reached.
import { createSave, getPlace, getState, listSaves, type PlaceView, type SaveInfo, type WalkView } from '../api';
import { counterFrom, type Counter } from './facts';
import { placeAt, placeKept } from './talk/place';
import { traceSave } from '../telemetry';

/** A counter comes with where its player was reading (`talk/place.ts`), and what a walk-through open there is drawn from. */
export type Loaded = { kind: 'counter'; counter: Counter; place: PlaceView; walk: WalkView | null } | { kind: 'no-save' } | { kind: 'closed' } | { kind: 'refused' };

/** The most recently played save, or undefined when there is none. Timestamps are compared as instants: their text varies in fraction and offset. */
export function newestSave(saves: SaveInfo[]): SaveInfo | undefined {
  let best: SaveInfo | undefined;
  for (const save of saves) {
    if (best === undefined || Date.parse(save.updated_at) > Date.parse(best.updated_at)) best = save;
  }
  return best;
}

async function counterOf(saveId: number, fetcher: typeof fetch): Promise<Loaded> {
  traceSave(saveId);
  await placeKept();
  const [state, place] = await Promise.all([getState(saveId, fetcher), getPlace(saveId, fetcher)]);
  if (!state.ok) return state.code === 'save_refused' ? { kind: 'refused' } : { kind: 'closed' };
  const walk = place.ok && place.value.after === state.value.commands ? place.value.walk : null;
  return { kind: 'counter', counter: counterFrom(state.value), place: placeAt(state.value.commands, place), walk };
}

let chosen: number | null = null;

/** The save the next counter opens, picked on the title or the saves screen; null means the newest. A chosen save is opened without listing the saves again; one deleted meanwhile shows the closed shop. */
export function chooseSave(saveId: number | null): void {
  chosen = saveId;
}

export async function loadCounter(fetcher: typeof fetch = fetch): Promise<Loaded> {
  if (chosen !== null) return counterOf(chosen, fetcher);
  const list = await listSaves(fetcher);
  if (!list.ok) return { kind: 'closed' };
  const save = newestSave(list.value.saves);
  return save === undefined ? { kind: 'no-save' } : counterOf(save.save_id, fetcher);
}

/** Starts the first save (which makes the browser's account) and loads its counter. */
export async function openShop(fetcher: typeof fetch = fetch): Promise<Loaded> {
  const save = await createSave(fetcher);
  return save.ok ? counterOf(save.value.save_id, fetcher) : { kind: 'closed' };
}
