// The page's calls to the API. Every type comes from generated/schema.d.ts, generated from the committed contract
// (generated/openapi.json); the page draws what these return and decides nothing itself.
import type { components } from '../generated/schema';

export type Health = components['schemas']['Health'];
export type SaveInfo = components['schemas']['SaveInfo'];
export type SaveList = components['schemas']['SaveList'];
export type HoldingView = components['schemas']['HoldingView'];
export type StateView = components['schemas']['StateView'];
export type YouView = components['schemas']['YouView'];
export type OpeningView = components['schemas']['OpeningView'];
export type PageView = components['schemas']['PageView'];
export type CounterView = components['schemas']['CounterView'];
export type LineView = components['schemas']['LineView'];
export type PersonView = components['schemas']['PersonView'];
export type DayView = components['schemas']['DayView'];
export type WeekDayView = components['schemas']['WeekDayView'];
export type LedgerView = components['schemas']['LedgerView'];
export type LapsedNoteView = components['schemas']['LapsedNoteView'];
export type LetGoView = components['schemas']['LetGoView'];
export type WantView = components['schemas']['WantView'];
export type TermView = components['schemas']['TermView'];
export type CommandResult = components['schemas']['CommandResult'];
export type PlaceView = components['schemas']['PlaceView'];
/** A place as `GET place` reads it: with what an open walk-through is drawn from. */
export type KeptPlaceView = components['schemas']['KeptPlaceView'];
export type WalkView = components['schemas']['WalkView'];
export type SaidView = components['schemas']['SaidView'];
/** A screen open over the counter, as a place keeps it (`PlaceView.screens`). */
export type Screen = PlaceView['screens'][number];
export type WaitPreviewView = components['schemas']['WaitPreviewView'];
export type OfferedWaitView = components['schemas']['OfferedWaitView'];
export type ShelfView = components['schemas']['ShelfView'];
export type IntroductionsView = components['schemas']['IntroductionsView'];
export type IntroductionView = components['schemas']['IntroductionView'];
export type JarView = components['schemas']['JarView'];
export type DueView = components['schemas']['DueView'];
export type CaseView = components['schemas']['CaseView'];
export type AheadView = components['schemas']['AheadView'];
export type EndSlotPreviewView = components['schemas']['EndSlotPreviewView'];
export type StayView = components['schemas']['StayView'];
export type WaitableView = components['schemas']['WaitableView'];
export type StockView = components['schemas']['StockView'];
export type RecipeView = components['schemas']['RecipeView'];
export type NeedView = components['schemas']['NeedView'];
export type SourceView = components['schemas']['SourceView'];
export type SourcingView = components['schemas']['SourcingView'];
export type HeldForView = components['schemas']['HeldForView'];
export type PayView = components['schemas']['PayView'];
export type RingView = components['schemas']['RingView'];
export type FeatureView = components['schemas']['FeatureView'];
export type StayUpView = components['schemas']['StayUpView'];
export type ChalkView = components['schemas']['ChalkView'];
export type AssessorView = components['schemas']['AssessorView'];
export type NightWorkView = components['schemas']['NightWorkView'];
export type CostsView = components['schemas']['CostsView'];
export type KeptLabelView = components['schemas']['KeptLabelView'];
export type ThreadingView = components['schemas']['ThreadingView'];
export type ReleaseWorkView = components['schemas']['ReleaseWorkView'];
export type UnthreadingView = components['schemas']['UnthreadingView'];
export type BottleView = components['schemas']['BottleView'];
export type CallWorkView = components['schemas']['CallWorkView'];
export type ForgetWorkView = components['schemas']['ForgetWorkView'];
export type ForgettingView = components['schemas']['ForgettingView'];
export type ScheduleView = components['schemas']['ScheduleView'];
export type GrimoireView = components['schemas']['GrimoireView'];
export type EntryView = components['schemas']['EntryView'];
export type WayPageView = components['schemas']['WayPageView'];
export type BlankListView = components['schemas']['BlankListView'];
export type AchievementView = components['schemas']['AchievementView'];
export type SupplyDayView = components['schemas']['SupplyDayView'];
export type RumourDayView = components['schemas']['RumourDayView'];
export type ArrivalView = components['schemas']['ArrivalView'];

/** A call that reached the api and succeeded; `ok: false` is any other outcome, with the http status (0: never reached it). */
/** `code` is the API's `{"error": code}` when a refusal carried one. */
export type Answer<T> = { ok: true; value: T } | { ok: false; status: number; code?: string };

export async function call<T>(fetcher: typeof fetch, path: string, init?: RequestInit): Promise<Answer<T>> {
  try {
    const response = await fetcher(path, { cache: 'no-store', credentials: 'same-origin', ...init });
    if (!response.ok) {
      const code = await response.json().then((b: { error?: unknown }) => (typeof b?.error === 'string' ? b.error : undefined), () => undefined);
      return { ok: false, status: response.status, code };
    }
    return { ok: true, value: (response.status === 204 ? undefined : await response.json()) as T };
  } catch {
    return { ok: false, status: 0 };
  }
}

export async function health(fetcher: typeof fetch = fetch): Promise<Health | null> {
  const answer = await call<Health>(fetcher, '/healthz');
  return answer.ok ? answer.value : null;
}

export function listSaves(fetcher: typeof fetch = fetch): Promise<Answer<SaveList>> {
  return call(fetcher, '/api/saves');
}

export function createSave(fetcher: typeof fetch = fetch): Promise<Answer<SaveInfo>> {
  return call(fetcher, '/api/saves', { method: 'POST' });
}

export function getState(saveId: number, fetcher: typeof fetch = fetch): Promise<Answer<StateView>> {
  return call(fetcher, `/api/saves/${saveId}/state`);
}

/** Where the save's player is reading at the counter; the start of the current beat when nothing kept still applies. */
export function getPlace(saveId: number, fetcher: typeof fetch = fetch): Promise<Answer<KeptPlaceView>> {
  return call(fetcher, `/api/saves/${saveId}/place`);
}

/** Moves the reading on: the line the slip stands at, whether the days-passed pages are open and the screens open over
 * the counter. Never a command. */
export function putPlace(saveId: number, body: { after: number; index: number; pages: boolean; screens: Screen[] }, fetcher: typeof fetch = fetch): Promise<Answer<undefined>> {
  return call(fetcher, `/api/saves/${saveId}/place`, {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
  });
}

/** One diagnosis case's public table: pieces and what the grimoire says of them, never the customer's truth, and each
 * feature's evidence ring as the save shows it. */
export function getCase(saveId: number, caseId: string, fetcher: typeof fetch = fetch): Promise<Answer<CaseView>> {
  return call(fetcher, `/api/saves/${saveId}/cases/${encodeURIComponent(caseId)}`);
}

/** One ring threading case as the page plays it: its places, charms and guided First, never which rings hold. */
export function getThreading(caseId: string, fetcher: typeof fetch = fetch): Promise<Answer<ThreadingView>> {
  return call(fetcher, `/api/threadings/${encodeURIComponent(caseId)}`);
}

/** One releasing case as the page plays it: the keeping as it hangs in the save now and its guided First, never which
 * plans release. */
export function getUnthreading(saveId: number, caseId: string, fetcher: typeof fetch = fetch): Promise<Answer<UnthreadingView>> {
  return call(fetcher, `/api/saves/${saveId}/unthreadings/${encodeURIComponent(caseId)}`);
}

/** A ring on the wall as it hangs, for a screen that shows what a working is paid for: the same table a releasing is
 * played from, with no guide. A ring with no cord written answers not found. */
export function getRingCord(saveId: number, ring: string, fetcher: typeof fetch = fetch): Promise<Answer<UnthreadingView>> {
  return call(fetcher, `/api/saves/${saveId}/rings/${encodeURIComponent(ring)}/cord`);
}

/** One calling case as the page plays it: its items, subjects, goal and guide, never which bottles call. */
export function getCalling(caseId: string, fetcher: typeof fetch = fetch): Promise<Answer<BottleView>> {
  return call(fetcher, `/api/callings/${encodeURIComponent(caseId)}`);
}

/** One forgetting case as the page plays it: the bundle and its guided First, never which plans forget. */
export function getForgetting(caseId: string, fetcher: typeof fetch = fetch): Promise<Answer<ForgettingView>> {
  return call(fetcher, `/api/forgettings/${encodeURIComponent(caseId)}`);
}

/** What a command came to: played, answered stale (the log moved on), refused by the rules with their code, refused
 * because this client has sent the most commands a day allows (`too_many_commands`), failed on the server (a 5xx but 503:
 * not a refusal, and the working did not lapse), or unreachable (a 503 `save_unavailable` is the shop closed for now). */
export type Outcome =
  | { kind: 'played'; result: CommandResult }
  | { kind: 'stale' }
  | { kind: 'refused'; code: string; line: LineView | null; allows?: string[] }
  | { kind: 'limited' }
  | { kind: 'failed' }
  | { kind: 'down' };

async function errorBody(response: Response): Promise<components['schemas']['RefusedBody']> {
  try {
    const body = (await response.json()) as Partial<components['schemas']['RefusedBody']>;
    return { error: typeof body.error === 'string' ? body.error : 'bad_request', line: body.line ?? null, allows: body.allows };
  } catch {
    return { error: 'bad_request', line: null };
  }
}

async function errorCode(response: Response): Promise<string> {
  return (await errorBody(response)).error;
}

let played: ((result: CommandResult) => void) | null = null;

/** The one listener told every played command's result, wherever on the page it was sent from: the counter keeps the
 * newest place from it, so what a screen over it writes next names the log length the server now holds. */
export function onPlayed(listener: ((result: CommandResult) => void) | null): void {
  played = listener;
}

export async function postCommand(
  saveId: number, after: number, kind: string, payload: Record<string, string | number | boolean | readonly string[] | null>, fetcher: typeof fetch = fetch,
): Promise<Outcome> {
  try {
    const response = await fetcher(`/api/saves/${saveId}/commands`, {
      method: 'POST', cache: 'no-store', credentials: 'same-origin',
      headers: { 'content-type': 'application/json' }, body: JSON.stringify({ after, kind, payload }),
    });
    if (response.ok) {
      const result = (await response.json()) as CommandResult;
      played?.(result);
      return { kind: 'played', result };
    }
    if (response.status === 409) return { kind: 'stale' };
    if (response.status === 422) {
      const body = await errorBody(response);
      return { kind: 'refused', code: body.error, line: body.line ?? null, ...(body.allows ? { allows: body.allows } : {}) };
    }
    if (response.status === 429 && (await errorCode(response)) === 'too_many_commands') return { kind: 'limited' };
    if (response.status >= 500 && response.status !== 503) return { kind: 'failed' };
    return { kind: 'down' };
  } catch {
    return { kind: 'down' };
  }
}

/** What ending the slot would let go and where it lands: the beats ahead, the hours, and what lapses as the day turns. */
export function getEndSlotPreview(saveId: number, fetcher: typeof fetch = fetch): Promise<Answer<EndSlotPreviewView>> {
  return call(fetcher, `/api/saves/${saveId}/end-slot-preview`);
}

/** Every feast and event a wait could name now, in the calendar's order, each with the day it lands on or the rules' refusal. */
/** The wall calendar's week: certain supply for today and the next two days, rumours beyond, who is expected. */
export function getSchedule(saveId: number, fetcher: typeof fetch = fetch): Promise<Answer<ScheduleView>> {
  return call(fetcher, `/api/saves/${saveId}/schedule`);
}

export function getGrimoire(saveId: number, fetcher: typeof fetch = fetch): Promise<Answer<GrimoireView>> {
  return call(fetcher, `/api/saves/${saveId}/grimoire`);
}

/** The account's jar shelf, across all its saves. */
export async function getJars(fetcher: typeof fetch = fetch): Promise<Answer<AchievementView[]>> {
  const answer = await call<components['schemas']['AchievementsView']>(fetcher, '/api/achievements');
  return answer.ok ? { ok: true, value: answer.value.jars } : answer;
}

/** Marks the jars the shelf showed as seen, so the back room's shelf stops glinting for them. */
export function seeJars(ids: string[], fetcher: typeof fetch = fetch): Promise<Answer<undefined>> {
  return call(fetcher, '/api/achievements/seen', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ ids }),
  });
}

/** What waiting for a feast or event would pass, from the save's current state: every day, what lapses, what rides along. */
export function getWaitPreview(saveId: number, target: string, fetcher: typeof fetch = fetch): Promise<Answer<WaitPreviewView>> {
  return call(fetcher, `/api/saves/${saveId}/wait-preview?target=${encodeURIComponent(target)}`);
}

export async function getWaitable(saveId: number, fetcher: typeof fetch = fetch): Promise<Answer<WaitableView[]>> {
  const answer = await call<components['schemas']['WaitablesView']>(fetcher, `/api/saves/${saveId}/waitable`);
  return answer.ok ? { ok: true, value: answer.value.items } : answer;
}
