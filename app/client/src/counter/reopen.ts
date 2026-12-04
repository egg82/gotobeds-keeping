// What lies over the counter, built from the screen a place names: the counter opens each sheet and the back room from
// its edge shelf through here, and a reload opens what the place kept, as it was drawn, with the diagnosis while its
// visit is at the counter and the opening's lines while they are served.
import type { PlaceView, Screen } from '../api';
import { BackRoomState, type Links } from '../backroom/state';
import type { Plan } from '../diagnosis/reading';
import { GrimoireSheet } from '../grimoire/sheet';
import type { PageState, StateStack } from '../shell/stack';
import type { Counter } from './facts';
import { OpeningState } from './opening/opening';
import type { MakeGuide } from './make/guide';
import { MakeSheet } from './make/sheet';
import { CalendarSheet } from './sheet';
import { ShelvesSheet } from './shelves/sheet';
import { SourceSheet } from './source/sheet';
import type { Send } from './talk/choices';
import { EndSheet } from './time/end';
import { WaitOfferSheet } from './time/offer';
import { WindowSheet } from './window-sheet';

/** What the screens need from the counter beneath. */
export interface Over {
  stack: StateStack;
  counter: Counter | null;
  place: PlaceView;
  send: Send;
  findClue(shelf: string): void;
  guide(): MakeGuide | null;
  links(): Links;
  named(counter: Counter): void;
  openCase(pencilled: Plan): void;
}

/** The state `screen` names, `above` laid on the back room in turn; null for one the counter cannot open now. The
 * diagnosis opens through `openCase`, which fetches its case first, so it too gives null. */
export function screenOf(screen: Screen, above: Screen | null, over: Over): PageState | null {
  const { stack, counter, send } = over;
  if (screen.screen === 'calendar') return new CalendarSheet(stack, counter, send, screen.wait ?? null);
  if (counter === null) return null;
  switch (screen.screen) {
    case 'back_room': return new BackRoomState(stack, counter.saveId, over.links(), { place: over.place, table: screen.table ?? null, over: above });
    case 'opening': return counter.opening === null ? null : new OpeningState(stack, counter, over.named, screen.index);
    case 'diagnosis':
      if (counter.visit?.beat === screen.visit) over.openCase({ marks: screen.marks, condition: screen.condition ?? null, remedy: screen.remedy ?? null });
      return null;
    case 'window': return new WindowSheet(stack, counter);
    case 'shelves': return new ShelvesSheet(stack, counter, (shelf) => over.findClue(shelf), screen.orders, screen.lifted ?? null);
    case 'grimoire': return new GrimoireSheet(stack, counter.saveId, fetch, { section: screen.section, page: screen.page });
    case 'make': return new MakeSheet(stack, counter, send, over.guide(), { ...screen.aside });
    case 'source': return new SourceSheet(stack, counter, send);
    case 'wait': return counter.offeredWait === null ? null : new WaitOfferSheet(stack, counter, send);
    case 'end_slot': return new EndSheet(stack, counter, send);
    default: return null;
  }
}
