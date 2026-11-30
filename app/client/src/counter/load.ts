// What the counter shows on the way in: the browser's newest save, none yet, or a shop that cannot be reached.
import { createSave, getState, listSaves, type SaveInfo } from '../api';
import { counterFrom, type Counter } from './facts';

export type Loaded = { kind: 'counter'; counter: Counter } | { kind: 'no-save' } | { kind: 'closed' };

/** The most recently played save, or undefined when there is none. */
export function newestSave(saves: SaveInfo[]): SaveInfo | undefined {
  let best: SaveInfo | undefined;
  for (const save of saves) {
    if (best === undefined || save.updated_at > best.updated_at) best = save;
  }
  return best;
}

async function counterOf(saveId: number, fetcher: typeof fetch): Promise<Loaded> {
  const state = await getState(saveId, fetcher);
  return state.ok ? { kind: 'counter', counter: counterFrom(state.value) } : { kind: 'closed' };
}

export async function loadCounter(fetcher: typeof fetch = fetch): Promise<Loaded> {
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
