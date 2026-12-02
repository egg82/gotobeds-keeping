// Every player action, once: what it is called, what it does (its outcome) and where it sits (its region). Screens
// refer to an action by id and never write their own button text (docs/decisions.md, "One action, one word, one
// place"); `render/actions.mjs` holds every drawn control to this table.
import type { IdleView } from '../api';
import { el, inert, type Child } from '../counter/dom';

/** What the player sees happen. `goes` leaves the current view and changes nothing (a sheet's Close, a working's way back,
 * a door, the menu); its label says where the player ends up. */
export type Outcome = 'next_line' | 'visitor_leaves' | 'opens_working' | 'opens_sheet' | 'spends_time' | 'commits' | 'declines' | 'goes';

/** Where a control sits: the slip's foot, the choices row, the edge shelf (the bar), the work surface (the counter top,
 * the back room's table), the wall (commission notes, keepings), inside a sheet, inside a working. */
export type Region = 'foot' | 'choices' | 'bar' | 'surface' | 'wall' | 'sheet' | 'working';

/** The fields a label names: a person's first name, a remedy, a slot, a count, or a content option's own name. */
export type Fill = Record<string, string | number>;

export interface Action {
  label: (f: Fill) => string;
  outcome: Outcome;
  region: Region;
  /** A second thing that happens with the outcome, which no other choice beside it may also do. */
  also?: Outcome;
  /** Drawn once per option or entry (an ask's pick, a patron's term, a wait's event, a recipe card, a wall note): one
   * action that may repeat, told apart by its fill, labelled from the option's own fields. */
  content?: true;
  /** The same action drawn in another region (a wall note's hand-over is the counter's): never both on one screen. */
  same?: string;
}

/** "Wait for the carter": an event's name, its leading article lowered to sit mid-sentence. */
export function waitLabel(name: string): string {
  return `Wait for ${name.replace(/^The /, 'the ')}`;
}

/** What a wait does, by the place of the vignette it will draw (`idle.place`): an hour spent there. */
const SIT_AT: Record<IdleView['place'], string> = {
  window: 'Watch the street', stove: 'Sit by the stove', door: 'Stand in the doorway', shop: 'Mind the shop',
};
const sitLabel = (f: Fill): string =>
  `${SIT_AT[f['place'] as IdleView['place']]} for ${f['hours'] === 1 ? 'an hour' : `${String(f['hours'])} hours`}`;

const fixed = (text: string) => (): string => text;
const named = (f: Fill): string => String(f['name']);
const lower = (f: Fill, key: string): string => String(f[key]).toLowerCase();

export const ACTIONS = {
  go_on: { label: fixed('Go on'), outcome: 'next_line', region: 'foot' },
  close_book: { label: fixed('Close the book'), outcome: 'next_line', region: 'foot' },

  look_into_it: { label: fixed('Look into it'), outcome: 'opens_working', region: 'choices' },
  keep_for_later: { label: fixed('Keep it for later'), outcome: 'visitor_leaves', region: 'choices' },
  turn_down: { label: fixed('Turn it down'), outcome: 'declines', region: 'choices' },
  take_trade: { label: fixed('Take the trade'), outcome: 'commits', region: 'choices' },
  let_go: { label: (f) => `Let ${String(f['who'])} go`, outcome: 'visitor_leaves', region: 'choices' },
  let_go_without: { label: (f) => `Let ${String(f['who'])} go without it`, outcome: 'visitor_leaves', region: 'choices' },
  hand_over: { label: (f) => `Hand over the ${lower(f, 'remedy')}`, outcome: 'commits', region: 'choices' },
  not_ready: { label: (f) => `Say the ${lower(f, 'remedy')} is not ready`, outcome: 'visitor_leaves', region: 'choices' },
  pick: { label: named, outcome: 'commits', region: 'choices', content: true },
  ask_term: { label: named, outcome: 'commits', region: 'choices', content: true },
  wait_offer: { label: (f) => `${waitLabel(String(f['event']))}: ${String(f['day'])}`,
    outcome: 'spends_time', also: 'visitor_leaves', region: 'choices' },
  sit: { label: sitLabel, outcome: 'spends_time', region: 'choices' },
  sit_out: { label: (f) => `Sit out the ${lower(f, 'slot')}`, outcome: 'spends_time', region: 'choices' },

  note_term: { label: named, outcome: 'commits', region: 'wall', content: true, same: 'ask_term' },
  note_hand_over: { label: fixed('Hand over'), outcome: 'commits', region: 'wall', content: true, same: 'hand_over' },
  note_turn_down: { label: fixed('Turn it down'), outcome: 'declines', region: 'wall', content: true, same: 'turn_down' },
  renew: { label: fixed('Renew'), outcome: 'opens_working', region: 'wall', content: true },

  open_shelves: { label: fixed('Shelves'), outcome: 'opens_sheet', region: 'surface' },
  open_supplies: { label: fixed('Supplies'), outcome: 'opens_sheet', region: 'surface' },
  open_mortar: { label: fixed('Mortar'), outcome: 'opens_sheet', region: 'surface' },
  open_work: { label: named, outcome: 'opens_working', region: 'surface', content: true },
  stay_up: { label: fixed("Stay up: costs a night's sleep"), outcome: 'spends_time', region: 'choices' },

  open_grimoire: { label: fixed('Grimoire'), outcome: 'opens_sheet', region: 'bar' },
  open_calendar: { label: fixed('Calendar'), outcome: 'opens_sheet', region: 'bar' },
  open_cords: { label: fixed('Cords'), outcome: 'opens_sheet', region: 'bar' },
  open_window: { label: fixed('Window'), outcome: 'opens_sheet', region: 'bar' },
  open_jars: { label: fixed('Jar shelf'), outcome: 'opens_sheet', region: 'bar' },
  end_slot: { label: (f) => `End ${lower(f, 'slot')}`, outcome: 'spends_time', region: 'bar' },
  menu: { label: fixed('Menu'), outcome: 'goes', region: 'bar' },
  // In the bar a door's destination is its outcome, so the bare place name says what it does, and fits a phone's bar on
  // one line. Leaving something (a working, a walk-through's end) says "Back to the …" (`back_to_room`).
  to_back_room: { label: fixed('Back room'), outcome: 'goes', region: 'bar' },
  to_counter: { label: fixed('Counter'), outcome: 'goes', region: 'bar' },

  close: { label: fixed('Close'), outcome: 'goes', region: 'sheet' },
  make: { label: fixed('Make'), outcome: 'commits', region: 'sheet', content: true },
  bring_in: { label: fixed('Do it'), outcome: 'commits', region: 'sheet', content: true },
  wait_for: { label: named, outcome: 'spends_time', region: 'sheet', content: true },
  wait_go: { label: fixed('Wait'), outcome: 'spends_time', region: 'sheet' },
  not_yet: { label: fixed('Not yet'), outcome: 'goes', region: 'sheet' },
  end_slot_go: { label: (f) => `End ${lower(f, 'slot')}`, outcome: 'spends_time', region: 'sheet' },
  sit_out_go: { label: (f) => `Sit out the ${lower(f, 'slot')}`, outcome: 'spends_time', region: 'sheet' },

  back_to_room: { label: (f) => `Back to the ${String(f['room'])}`, outcome: 'goes', region: 'working' },
  settle_on_it: { label: fixed('Settle on it'), outcome: 'commits', region: 'working' },
  tie_off: { label: fixed('Tie off'), outcome: 'commits', region: 'working' },
  unthread: { label: fixed('Unthread it'), outcome: 'commits', region: 'working' },
  seal: { label: fixed('Seal it'), outcome: 'commits', region: 'working' },
  light_bundle: { label: fixed('Light the bundle'), outcome: 'commits', region: 'working' },
} as const satisfies Record<string, Action>;

export type ActionId = keyof typeof ACTIONS;

export function labelOf(id: ActionId, fill: Fill = {}): string {
  return (ACTIONS[id] as Action).label(fill);
}

/** Marks `node` as the control for `id`, so the gate can find it by id and check its label against `fill`. */
export function tag<T extends HTMLElement>(node: T, id: ActionId, fill: Fill = {}): T {
  node.dataset['action'] = id;
  if (Object.keys(fill).length > 0) node.dataset['fill'] = JSON.stringify(fill);
  return node;
}

/** Marks `node` as the region its controls sit in. */
export function region<T extends HTMLElement>(node: T, where: Region): T {
  node.dataset['region'] = where;
  return node;
}

/** Marks `node` as one decision: no two different actions in it may share an outcome. */
export function decision<T extends HTMLElement>(node: T): T {
  node.dataset['decision'] = '';
  return node;
}

/** Marks `node` as a sheet: its controls sit in the sheet region and make one decision. */
export function sheetOf<T extends HTMLElement>(node: T): T {
  return decision(region(node, 'sheet'));
}

/** The button for `id`: its label first, then `extra` (a price, a note), the label then its bold title. With `onTap`
 * null it is drawn but inert. */
export function actionButton(doc: Document, id: ActionId, fill: Fill, className: string,
  onTap: ((control: HTMLButtonElement) => void) | null, ...extra: Child[]): HTMLButtonElement {
  return iconButton(doc, id, fill, className, onTap, [], extra);
}

/** As `actionButton`, with `before` (an icon) ahead of the label, and the label in a span of its own. */
export function iconButton(doc: Document, id: ActionId, fill: Fill, className: string,
  onTap: ((control: HTMLButtonElement) => void) | null, before: Child[], extra: Child[] = []): HTMLButtonElement {
  const text = labelOf(id, fill);
  const label = before.length > 0 ? el(doc, 'span', '', text) : extra.length > 0 ? el(doc, 'b', '', text) : text;
  const button = onTap === null ? inert(doc, className, ...before, label, ...extra) : el(doc, 'button', className, ...before, label, ...extra);
  if (onTap !== null) {
    button.type = 'button';
    button.addEventListener('click', () => onTap(button));
  }
  return tag(button, id, fill);
}
