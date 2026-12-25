// What lies over the counter, built from the screen a place names: the counter opens each sheet and the back room from
// its edge shelf through here, and a reload opens what the place kept, as it was drawn, with the diagnosis or an everyday
// bottle, knot or smoke while its visit is at the counter and the opening's lines while they are served.
import type { CounterView, PlaceView, Screen, WalkView } from '../api';
import { BackRoomState, type Links } from '../backroom/state';
import type { Pencilled } from './talk/surface';
import { GrimoireSheet } from '../grimoire/sheet';
import type { PageState, StateStack } from '../shell/stack';
import { counterFrom, type Counter } from './facts';
import { OpeningState } from './opening/opening';
import type { MakeGuide } from './make/guide';
import { MakeSheet } from './make/sheet';
import { CalendarSheet } from './sheet';
import { ShelvesSheet } from './shelves/sheet';
import { SourceSheet } from './source/sheet';
import type { Payload, Send } from './talk/choices';
import { EndSheet } from './time/end';
import { WaitOfferSheet } from './time/offer';
import { WindowSheet } from './window/window-sheet';
import { LetItGoSheet } from './time/let-it-go';
import { noteOf } from './talk/ledger';

/** What the screens need from the counter beneath. */
export interface Over {
  stack: StateStack;
  counter: Counter | null;
  place: PlaceView;
  send: Send;
  record(kind: string, payload: Payload, then?: (played: boolean) => void): void;
  guide(): MakeGuide | null;
  links(): Links;
  named(counter: Counter): void;
  /** `walked`: the visit a walk-through a reload found open was drawn for, the counter's no longer. */
  openCase(pencilled: Pencilled, walked?: CounterView): void;
}

/** The edge shelf's and the counter's ways into those screens, each opened fresh through `open`. */
export function openers(open: (screen: Screen) => void) {
  return {
    openCalendar: () => open({ screen: 'calendar', wait: null }),
    openWindow: () => open({ screen: 'window' }),
    openShelves: () => open({ screen: 'shelves', orders: {} }),
    openGrimoire: () => open({ screen: 'grimoire', section: 0, page: 0 }),
    openMortar: () => open({ screen: 'make', aside: {} }),
    openSupplies: () => open({ screen: 'source' }),
    openWait: () => open({ screen: 'wait' }),
    openBackRoom: () => open({ screen: 'back_room', table: null }),
  };
}

/** The state `screen` names, `above` laid on the back room in turn and `walk` what a walk-through on top is drawn from;
 * null for one the counter cannot open now. The diagnosis opens through `openCase`, which fetches its case first, so it
 * too gives null. */
export function screenOf(screen: Screen, above: Screen | null, over: Over, walk: WalkView | null = null): PageState | null {
  const { stack, counter, send } = over;
  if (screen.screen === 'calendar') return new CalendarSheet(stack, counter, send, screen.wait ?? null);
  if (counter === null) return null;
  switch (screen.screen) {
    case 'back_room': return new BackRoomState(stack, counter.saveId, over.links(), { place: over.place, table: screen.table ?? null, over: above, walk });
    case 'opening': return counter.opening === null ? null : new OpeningState(stack, counter, over.named, screen.index);
    case 'diagnosis': {
      const visit = screen.walked ? (walk === null ? null : counterFrom(walk.state).visit) : counter.visit;
      const plan = { marks: screen.marks, condition: screen.condition ?? null, remedy: screen.remedy ?? null };
      if (visit?.beat === screen.visit) over.openCase({ plan }, screen.walked ? visit : undefined);
      return null;
    }
    case 'bottle': {
      const visit = screen.walked ? (walk === null ? null : counterFrom(walk.state).visit) : counter.visit;
      if (visit?.beat === screen.visit) over.openCase({ list: screen.plan ?? [] }, screen.walked ? visit : undefined);
      return null;
    }
    case 'threading': {
      const visit = screen.walked ? (walk === null ? null : counterFrom(walk.state).visit) : counter.visit;
      const cord = { ring: screen.ring ?? [], picked: screen.picked ?? null };
      if (visit?.beat === screen.visit) over.openCase({ cord }, screen.walked ? visit : undefined);
      return null;
    }
    case 'forgetting': {
      const visit = screen.walked ? (walk === null ? null : counterFrom(walk.state).visit) : counter.visit;
      const burn = { light: screen.light ?? null, wet: screen.wet ?? null, cut: screen.cut ?? null };
      if (visit?.beat === screen.visit) over.openCase({ burn }, screen.walked ? visit : undefined);
      return null;
    }
    case 'window': return new WindowSheet(stack, counter);
    case 'shelves': return new ShelvesSheet(stack, counter, (kind, payload, then) => over.record(kind, payload, then), screen.orders, screen.lifted ?? null);
    case 'grimoire': return new GrimoireSheet(stack, counter.saveId, fetch, { section: screen.section, page: screen.page });
    case 'make': return new MakeSheet(stack, counter, send, over.guide(), { ...screen.aside });
    case 'source': return new SourceSheet(stack, counter, send);
    case 'wait': return counter.offeredWait === null ? null : new WaitOfferSheet(stack, counter, send);
    case 'end_slot': return new EndSheet(stack, counter, send);
    case 'let_it_go': {
      const entry = counter.ledger.find((e) => e.visit === screen.visit);
      const ask = entry === undefined ? null : noteOf(entry).letGo;
      return ask === null ? null : new LetItGoSheet(stack, ask, send, counter.commands);
    }
    default: return null;
  }
}
