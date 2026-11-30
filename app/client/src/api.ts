// The page's calls to the API. Every type comes from generated/schema.d.ts, generated from the committed contract
// (generated/openapi.json); the page draws what these return and decides nothing itself.
import type { components } from '../generated/schema';

export type Health = components['schemas']['Health'];
export type SaveInfo = components['schemas']['SaveInfo'];
export type StateView = components['schemas']['StateView'];

/** A call that reached the api and succeeded; `ok: false` is any other outcome. */
export type Answer<T> = { ok: true; value: T } | { ok: false };

async function call<T>(fetcher: typeof fetch, path: string, init?: RequestInit): Promise<Answer<T>> {
  try {
    const response = await fetcher(path, { cache: 'no-store', credentials: 'same-origin', ...init });
    return response.ok ? { ok: true, value: (await response.json()) as T } : { ok: false };
  } catch {
    return { ok: false };
  }
}

export async function health(fetcher: typeof fetch = fetch): Promise<Health | null> {
  const answer = await call<Health>(fetcher, '/healthz');
  return answer.ok ? answer.value : null;
}

export function listSaves(fetcher: typeof fetch = fetch): Promise<Answer<{ saves: SaveInfo[] }>> {
  return call(fetcher, '/api/saves');
}

export function createSave(fetcher: typeof fetch = fetch): Promise<Answer<SaveInfo>> {
  return call(fetcher, '/api/saves', { method: 'POST' });
}

export function getState(saveId: number, fetcher: typeof fetch = fetch): Promise<Answer<StateView>> {
  return call(fetcher, `/api/saves/${saveId}/state`);
}
