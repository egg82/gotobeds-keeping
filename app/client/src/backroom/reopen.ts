// What a reload brings back over the back room (`state.ts`): the lines its table read, and the sheet or working that
// lay over it, opened again while the room still offers it. A working's pencilled plan goes to its surface, which keeps
// only what still fits its case.
import type { LineView, PlaceView, Screen, WalkView } from '../api';
import type { At } from '../grimoire/model';
import type { LetGoAsk } from '../counter/time/let-it-go';
import { backRoomFrom, type BackRoom, type CallFacts, type ForgetFacts, type ReleaseFacts, type RenewFacts, type WorkFacts } from './facts';
import type { Plans } from './working';

/** What the room's table reads, as a place keeps it: what the place's command said, its note, or nothing. */
export type Table = 'said' | 'note' | null;

/** A line the shop says on the room's table, from the page rather than the server. */
export function shopLine(id: string, text: string): LineView {
  return { id, speaker: { kind: 'shop', id: null, name: null }, mood: 'neutral', spans: [{ text, points_at: [], cue: null }], figures: [] };
}

/** The lines `table` names in `place`. */
export function tableOf(place: PlaceView, table: Table): LineView[] {
  if (table === 'said') return place.said.map((s) => s.line);
  return table === 'note' && place.note !== null ? [shopLine('note', place.note)] : [];
}

type Work = WorkFacts | ReleaseFacts | CallFacts | ForgetFacts;

/** How the room opens each screen again. */
export interface Over {
  window(): void;
  jars(): void;
  end(): void;
  calendar(wait: string | null): void;
  grimoire(at: At): void;
  letGo(ask: LetGoAsk): void;
  release(work: ReleaseFacts): void;
  renew(renew: RenewFacts): void;
  work(work: Work, plan: Plans): void;
}

function workable<T extends Work>(works: T[], visit: string): T | undefined {
  return works.find((w) => w.visit === visit && w.workable);
}

/** Opens `over` again through `hands`; a working the room no longer offers, or offers but cannot be worked, stays shut.
 * A walk-through is drawn from the room as `walk` says it stood before the commit, and stays shut without it. */
export function reopenOver(over: Screen, now: BackRoom, hands: Over, walk: WalkView | null = null): void {
  const walked = 'walked' in over && over.walked;
  if (walked && (walk === null || (over.screen === 'unthreading' && walk.unthreading === null))) return;
  const room = walked && walk !== null ? backRoomFrom(walk.state) : now;
  const done = walked && walk !== null ? { walked: { unthreading: walk.unthreading } } : {};
  const open = (work: Work | undefined, plan: Plans): void => { if (work !== undefined) hands.work(work, { ...plan, ...done }); };
  switch (over.screen) {
    case 'window': return hands.window();
    case 'jars': return hands.jars();
    case 'end_slot': return hands.end();
    case 'let_it_go': {
      const ask = now.callings.find((w) => w.visit === over.visit)?.letGo ?? null;
      return ask === null ? undefined : hands.letGo(ask);
    }
    case 'ring_sheet': {
      const release = over.visit == null ? undefined : now.releases.find((w) => w.visit === over.visit && w.oneTap && w.workable);
      if (release !== undefined) return hands.release(release);
      const renew = over.visit == null ? now.rings.find((r) => r.ring === over.ring)?.renew : null;
      return renew?.workable === true ? hands.renew(renew) : undefined;
    }
    case 'calendar': return hands.calendar(over.wait ?? null);
    case 'grimoire': return hands.grimoire({ section: over.section, page: over.page });
    case 'threading': return open(workable(room.work, over.visit), { ring: { ring: over.ring, picked: over.picked ?? null } });
    case 'unthreading': return open(workable(room.releases, over.visit), { list: over.plan });
    case 'bottle': return open(workable(room.callings, over.visit), { list: over.plan });
    case 'forgetting': return open(workable(room.forgettings, over.visit), { burn: { light: over.light ?? null, wet: over.wet ?? null, cut: over.cut ?? null } });
    default: return undefined;
  }
}
