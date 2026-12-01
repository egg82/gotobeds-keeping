// The front screens' calls: who this browser is, its saves, and the transfer code and join. Every failure becomes one
// of a few reasons, so the screens never read a status number or an error body.
import { call, listSaves, type Answer, type SaveInfo, type SaveList } from '../api';
import type { components } from '../../generated/schema';

export type JoinPreview = components['schemas']['JoinPreview'];
export type TransferCode = components['schemas']['TransferCode'];

/** Why a call did not come back with its answer. `over` is the cap on saves; `bad-code` a code that is wrong, spent or run out. */
export type Why = 'offline' | 'limit' | 'bad-code' | 'over' | 'gone' | 'down';
export type Result<T> = { ok: true; value: T } | { ok: false; why: Why };

function why(status: number): Why {
  if (status === 0) return 'offline';
  if (status === 429) return 'limit';
  if (status === 400) return 'bad-code';
  if (status === 409) return 'over';
  if (status === 404 || status === 401) return 'gone';
  return 'down';
}

function result<T>(answer: Answer<T>): Result<T> {
  return answer.ok ? answer : { ok: false, why: why(answer.status) };
}

const json = (body: unknown): RequestInit => ({ method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });

export async function saves(fetcher: typeof fetch = fetch): Promise<Result<SaveList>> {
  return result(await listSaves(fetcher));
}

export async function begin(fetcher: typeof fetch = fetch): Promise<Result<SaveInfo>> {
  return result(await call<SaveInfo>(fetcher, '/api/saves', { method: 'POST' }));
}

export async function remove(saveId: number, fetcher: typeof fetch = fetch): Promise<Result<undefined>> {
  return result(await call<undefined>(fetcher, `/api/saves/${saveId}`, { method: 'DELETE' }));
}

/** Whether this browser has an account yet; a browser that has never made a save has no code to show. */
export async function hasAccount(fetcher: typeof fetch = fetch): Promise<Result<boolean>> {
  const answer = result(await call<{ account: boolean }>(fetcher, '/api/me'));
  return answer.ok ? { ok: true, value: answer.value.account } : answer;
}

export async function makeCode(fetcher: typeof fetch = fetch): Promise<Result<TransferCode>> {
  return result(await call<TransferCode>(fetcher, '/api/transfer-code', { method: 'POST' }));
}

export async function preview(code: string, fetcher: typeof fetch = fetch): Promise<Result<JoinPreview>> {
  return result(await call<JoinPreview>(fetcher, '/api/join-preview', json({ code })));
}

export async function join(code: string, fetcher: typeof fetch = fetch): Promise<Result<{ moved: number }>> {
  return result(await call<{ moved: number }>(fetcher, '/api/join', json({ code })));
}
