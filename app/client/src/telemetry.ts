// The page's playthrough trace (docs/decisions/account.md, "A playthrough is traced by ids"): what the player opened,
// pencilled, tapped in vain and read, sent to the api's `/api/page-events`, which logs each report as one line for the
// trace reader. Ids, counts and durations only: never a line's words, never anything the player typed. Every call is a
// silent no-op until `startTelemetry` runs, and when a report cannot be sent; a report never breaks the page.
import type { components } from '../generated/schema';

type Schemas = components['schemas'];
/** One report as the contract allows it, without the save and timing every report carries. */
export type Report = DistributiveOmit<Schemas['MinigameOpenEvent'] | Schemas['MinigameCloseEvent'] | Schemas['StepAddEvent']
  | Schemas['StepUndoEvent'] | Schemas['RefusedEvent'] | Schemas['RulesOpenEvent'] | Schemas['PanelOpenEvent']
  | Schemas['DwellEvent'] | Schemas['LeaveEvent'] | Schemas['LongTaskEvent'] | Schemas['ErrorEvent'], 'save' | 'since'>;
type DistributiveOmit<T, K extends PropertyKey> = T extends unknown ? Omit<T, K> : never;

/** Where a page state stands, for the trace: a screen or sheet, and a minigame's case when it is one. */
export interface Spot {
  screen: string;
  case?: string;
}

/** Sends one serialized report; `beacon` when the page is being hidden or closed. */
export type Send = (body: string, beacon: boolean) => void;

export const URL_PATH = '/api/page-events';
const MAX_REPORTS = 3000; // per page load: a loop that reports cannot flood the logs
const MAX_ERRORS = 20;
const MAX_LEAVES = 20;
const MAX_STALLS = 20;
const STALL_MS = 1000; // a main-thread task blocked this long is reported
const CLASS_NAME = /^[A-Za-z_$][\w$]{0,39}$/;
const ID = /^[A-Za-z0-9_.:-]{1,64}$/;

/** The trace of one page load. Ids that do not fit the contract's id shape are left out, never sent. */
export class Tracer {
  private save: number | null = null;
  private readonly lastAt = new Map<number, number>();
  private readonly openAt = new Map<string, number>();
  private line: { id: string; at: number } | null = null;
  private reports = 0;
  private errors = 0;
  private leaves = 0;
  private stalls = 0;
  /** This leave has been reported; the page coming back to the front re-arms it. */
  private leftSent = false;

  constructor(private readonly send: Send, private readonly spots: () => readonly Spot[], private readonly now: () => number) {}

  /** The save the counter opened: every report from now on carries it. */
  setSave(id: number): void {
    this.save = id;
  }

  report(event: Report, beacon = false): void {
    if (this.reports >= MAX_REPORTS) return;
    this.reports += 1;
    const at = this.now();
    const save = this.save;
    const before = save === null ? undefined : this.lastAt.get(save);
    if (save !== null) this.lastAt.set(save, at);
    const since = before === undefined ? undefined : seconds(at - before);
    try {
      this.send(JSON.stringify({ ...event, ...(save === null ? {} : { save }), ...(since === undefined ? {} : { since }) }), beacon);
    } catch {
      // a report that cannot be sent is dropped
    }
  }

  /** A state was pushed: a minigame opening, or a screen or sheet shown. */
  opened(spot: Spot): void {
    if (!ID.test(spot.screen)) return;
    if (spot.case === undefined) {
      this.report({ kind: 'panel_open', panel: spot.screen });
    } else if (ID.test(spot.case)) {
      this.openAt.set(`${spot.screen}/${spot.case}`, this.now());
      this.report({ kind: 'minigame_open', minigame: spot.screen, case: spot.case });
    }
  }

  /** A state was popped: a minigame closing reports how long it was open. */
  closed(spot: Spot): void {
    const key = `${spot.screen}/${spot.case ?? ''}`;
    const since = this.openAt.get(key);
    if (spot.case === undefined || since === undefined) return;
    this.openAt.delete(key);
    this.report({ kind: 'minigame_close', minigame: spot.screen, case: spot.case, seconds: seconds(this.now() - since) });
  }

  step(control: HTMLElement, undone: boolean): void {
    const piece = control.dataset['key'];
    if (piece !== undefined && ID.test(piece)) this.report({ kind: undone ? 'step_undo' : 'step_add', piece });
  }

  refused(control: HTMLElement): void {
    const key = control.dataset['key'] ?? control.className.trim().split(/\s+/).join('.');
    const target = key.slice(0, 64);
    if (ID.test(target)) this.report({ kind: 'refused', target });
  }

  rulesOpened(): void {
    const minigame = this.minigame();
    if (minigame !== null) this.report({ kind: 'rules_open', minigame: minigame.screen });
  }

  /** The line on screen now, or null for none: the one it replaces reports how long it was shown. */
  lineShown(id: string | null): void {
    if (id === this.line?.id) return;
    const was = this.line;
    const at = this.now();
    this.line = id === null || !ID.test(id) ? null : { id, at };
    if (was !== null) this.report({ kind: 'dwell', line: was.id, seconds: seconds(at - was.at) });
  }

  /** `name` is the error's class name only: a message can quote what the player typed. */
  error(name: string, source: string): void {
    if (this.errors >= MAX_ERRORS) return;
    this.errors += 1;
    const cut = source.replace(/[^A-Za-z0-9_.:/-]/g, '').slice(-120);
    this.report({ kind: 'error', name: CLASS_NAME.test(name) ? name : 'Error', source: cut });
  }

  /** A close fires visibilitychange (hidden) and then pagehide: one report per leave, re-armed when the page is shown. */
  leave(): void {
    if (this.leftSent || this.leaves >= MAX_LEAVES) return;
    this.leftSent = true;
    this.leaves += 1;
    const top = this.spots().at(-1);
    const minigame = this.minigame();
    this.report({
      kind: 'leave', screen: top !== undefined && ID.test(top.screen) ? top.screen : 'none',
      ...(minigame === null ? {} : { minigame: minigame.screen, case: minigame.case }),
    }, true);
  }

  /** The main thread was blocked for `ms` (a `longtask` entry): reported on the screen it happened on when over a second. */
  stalled(ms: number): void {
    if (!(ms > STALL_MS) || this.stalls >= MAX_STALLS) return;
    this.stalls += 1;
    const top = this.spots().at(-1);
    this.report({ kind: 'long_task', screen: top !== undefined && ID.test(top.screen) ? top.screen : 'none', seconds: seconds(ms) });
  }

  shown(): void {
    this.leftSent = false;
  }

  private minigame(): Spot | null {
    const found = [...this.spots()].reverse().find((s) => s.case !== undefined);
    return found !== undefined && ID.test(found.screen) && ID.test(found.case ?? '') ? found : null;
  }
}

function seconds(ms: number): number {
  return Math.max(0, Math.round(ms / 100) / 10);
}

let tracer: Tracer | null = null;

/** Once, from main.ts: reports go to the api from now on, and the page's errors and leaves are reported. */
export function startTelemetry(win: Window, spots: () => readonly Spot[]): void {
  tracer = new Tracer(beaconOrFetch(win), spots, () => win.performance.now());
  const t = tracer;
  win.addEventListener('error', (ev) => t.error(errorName(ev.error), ev.filename ? `${ev.filename.split('/').pop()}:${ev.lineno}` : ''));
  win.addEventListener('unhandledrejection', (ev) => {
    const reason: unknown = ev.reason;
    t.error(reason instanceof Error ? reason.name : 'rejected', topFrame(reason));
  });
  win.addEventListener('pagehide', () => t.leave());
  observeStalls(win, (ms) => t.stalled(ms));
  win.document.addEventListener('visibilitychange', () => {
    if (win.document.visibilityState === 'hidden') t.leave();
    else t.shown();
  });
}

/** Feeds each `longtask` entry's duration to `onStall`; does nothing where the browser lacks the entry type. */
function observeStalls(win: Window, onStall: (ms: number) => void): void {
  const Observer = (win as Window & { PerformanceObserver?: typeof PerformanceObserver }).PerformanceObserver;
  if (Observer === undefined) return;
  try {
    new Observer((list) => {
      for (const entry of list.getEntries()) onStall(entry.duration);
    }).observe({ type: 'longtask' });
  } catch {
    // no PerformanceObserver, or no longtask entry type: stalls go unreported
  }
}

function beaconOrFetch(win: Window): Send {
  return (body, beacon) => {
    if (beacon && win.navigator.sendBeacon?.(URL_PATH, new Blob([body], { type: 'application/json' }))) return;
    void win.fetch(URL_PATH, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body, keepalive: true, credentials: 'same-origin',
    }).catch(() => undefined);
  };
}

function errorName(e: unknown): string {
  return e instanceof Error ? e.name : 'Error';
}

function topFrame(e: unknown): string {
  const frame = e instanceof Error ? /\(?([^\s()]+:\d+):\d+\)?\s*$/m.exec((e.stack ?? '').split('\n').slice(1, 2).join('\n')) : null;
  return frame?.[1]?.split('/').pop() ?? '';
}

export const traceSave = (id: number): void => tracer?.setSave(id);
export const traceOpened = (spot: Spot): void => tracer?.opened(spot);
export const traceClosed = (spot: Spot): void => tracer?.closed(spot);
export const traceStep = (control: HTMLElement, undone: boolean): void => tracer?.step(control, undone);
export const traceRefused = (control: HTMLElement): void => tracer?.refused(control);
export const traceLine = (id: string | null): void => tracer?.lineShown(id);

/** Reports the rules opening when the player opens them (a redraw that reopens them is not the player). */
export function traceRules(details: HTMLDetailsElement): HTMLDetailsElement {
  details.firstElementChild?.addEventListener('click', () => {
    if (!details.open) tracer?.rulesOpened();
  });
  return details;
}
