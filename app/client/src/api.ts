// The page's calls to the API. Every type comes from generated/schema.d.ts, generated from the committed contract
// (generated/openapi.json); the page draws what these return and decides nothing itself.
import type { components } from '../generated/schema';

export type Health = components['schemas']['Health'];
export type SaveInfo = components['schemas']['SaveInfo'];
export type StateView = components['schemas']['StateView'];
export type CounterView = components['schemas']['CounterView'];
export type LineView = components['schemas']['LineView'];
export type PersonView = components['schemas']['PersonView'];
export type DayView = components['schemas']['DayView'];
export type LedgerView = components['schemas']['LedgerView'];
export type CommandResult = components['schemas']['CommandResult'];
export type WaitPreviewView = components['schemas']['WaitPreviewView'];
export type DueView = components['schemas']['DueView'];
export type CaseView = components['schemas']['CaseView'];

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

/** One diagnosis case's public table: pieces and what the grimoire says of them, never the customer's truth. */
export function getCase(caseId: string, fetcher: typeof fetch = fetch): Promise<Answer<CaseView>> {
  return call(fetcher, `/api/cases/${encodeURIComponent(caseId)}`);
}

/** What a command came to: played, answered stale (the log moved on), refused by the rules with their code, or unreachable. */
export type Outcome =
  | { kind: 'played'; result: CommandResult }
  | { kind: 'stale' }
  | { kind: 'refused'; code: string }
  | { kind: 'down' };

async function errorCode(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { error?: unknown };
    return typeof body.error === 'string' ? body.error : 'bad_request';
  } catch {
    return 'bad_request';
  }
}

export async function postCommand(
  saveId: number, after: number, kind: string, payload: Record<string, string>, fetcher: typeof fetch = fetch,
): Promise<Outcome> {
  try {
    const response = await fetcher(`/api/saves/${saveId}/commands`, {
      method: 'POST', cache: 'no-store', credentials: 'same-origin',
      headers: { 'content-type': 'application/json' }, body: JSON.stringify({ after, kind, payload }),
    });
    if (response.ok) return { kind: 'played', result: (await response.json()) as CommandResult };
    if (response.status === 409) return { kind: 'stale' };
    if (response.status === 422) return { kind: 'refused', code: await errorCode(response) };
    return { kind: 'down' };
  } catch {
    return { kind: 'down' };
  }
}

/** What a wait to `target` would do, or why it cannot be had: the rules' refusal code, or the api unreachable. */
export type Previewed = { kind: 'ok'; preview: WaitPreviewView } | { kind: 'refused'; code: string } | { kind: 'down' };

export async function getWaitPreview(saveId: number, target: string, fetcher: typeof fetch = fetch): Promise<Previewed> {
  try {
    const response = await fetcher(`/api/saves/${saveId}/wait-preview?target=${encodeURIComponent(target)}`, { cache: 'no-store', credentials: 'same-origin' });
    if (response.ok) return { kind: 'ok', preview: (await response.json()) as WaitPreviewView };
    if (response.status === 422) return { kind: 'refused', code: await errorCode(response) };
    return { kind: 'down' };
  } catch {
    return { kind: 'down' };
  }
}
