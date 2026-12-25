// Every player action, once: what it is called, what it does (its outcome) and where it sits (its region). Screens
// refer to an action by id and never write their own button text (docs/decisions/principles.md, "One action, one word,
// one place"); `render/actions.mjs` holds every drawn control to this table.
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
  /** Drawn once per option or entry (an ask's pick, a patron's term, a wait's event, a recipe card, a wall note): one
   * action that may repeat, told apart by its fill, labelled from the option's own fields. */
  content?: true;
  /** The same action drawn in another region (a wall note's term is the counter's): never both on one screen. */
  same?: string;
  /** It ends the slot: at most one such control is live on a screen (two would be one button). "Go on" never ends it. */
  passes?: true;
}

/** "Wait for the carter": an event's name, its leading article lowered to sit mid-sentence. */
export function waitLabel(name: string): string {
  return `Wait for ${name.replace(/^The /, 'the ')}`;
}

const fixed = (text: string) => (): string => text;
const named = (f: Fill): string => String(f['name']);
const lower = (f: Fill, key: string): string => String(f[key]).toLowerCase();

/** "Let Bryony go without it": the one wording of letting a visitor go with what they are owed left unmade, on the counter's
 * choice and on the wall's note alike. */
const letGoWithout = (f: Fill): string => `Let ${String(f['who'])} go without it`;

/** "End morning", or "End morning · to night" when `lands` names where ending passes to. */
const endLabel = (f: Fill): string => `End ${lower(f, 'slot')}${f['lands'] === undefined ? '' : ` · to ${boundDate(String(f['lands']))}`}`;

/** The landing's day number held to its month ("15 Mar") with a non-breaking space, the weekday left free: a wrapped label
 * never splits the date's number from its month. */
function boundDate(lands: string): string {
  return lands.replace(/(\d+) (?=[A-Za-z])/, '$1\u00a0');
}

export const ACTIONS = {
  go_on: { label: (f) => (f['act'] === undefined ? 'Go on' : String(f['act'])), outcome: 'next_line', region: 'foot' },

  look_into_it: { label: fixed('Look into it'), outcome: 'opens_working', region: 'choices' },
  keep_for_later: { label: fixed('Keep it for later'), outcome: 'visitor_leaves', region: 'choices' },
  turn_down: { label: fixed('Turn it down'), outcome: 'declines', region: 'choices' },
  take_trade: { label: fixed('Take the trade'), outcome: 'commits', region: 'choices' },
  let_go: { label: (f) => `Let ${String(f['who'])} go`, outcome: 'visitor_leaves', region: 'choices' },
  let_go_without: { label: letGoWithout, outcome: 'visitor_leaves', region: 'choices' },
  not_ready: { label: (f) => `Say the ${lower(f, 'remedy')} is not ready`, outcome: 'visitor_leaves', region: 'choices' },
  pick: { label: named, outcome: 'commits', region: 'choices', content: true },
  ask_term: { label: named, outcome: 'commits', region: 'choices', content: true },
  wait_offer: { label: (f) => `${waitLabel(String(f['event']))}: ${String(f['day'])}`, outcome: 'spends_time', region: 'choices' },

  note_term: { label: named, outcome: 'commits', region: 'wall', content: true, same: 'ask_term' },
  set_aside: { label: fixed('Set one aside'), outcome: 'commits', region: 'wall', content: true },
  note_turn_down: { label: fixed('Turn it down'), outcome: 'declines', region: 'wall', content: true, same: 'turn_down' },
  note_decline: { label: named, outcome: 'declines', region: 'wall', content: true, same: 'turn_down' },
  move_aside: { label: (f) => `Use ${String(f['who'])}'s ${lower(f, 'remedy')}`, outcome: 'commits', region: 'wall', content: true },
  let_it_go: { label: letGoWithout, outcome: 'declines', region: 'wall', content: true },
  let_want_go: { label: letGoWithout, outcome: 'declines', region: 'wall', content: true, same: 'turn_down' },
  let_it_go_slip: { label: (f) => `Send ${String(f['left'])} back to ${String(f['who'])}`, outcome: 'declines', region: 'wall', content: true },
  renew: { label: (f) => `Renew: ${named(f)}`, outcome: 'opens_working', region: 'wall', content: true },
  renew_slip: { label: (f) => `Renew: ${named(f)}`, outcome: 'opens_working', region: 'surface', content: true, same: 'renew' },

  open_shelves: { label: fixed('Shelves'), outcome: 'opens_sheet', region: 'surface' },
  open_supplies: { label: fixed('Supplies'), outcome: 'opens_sheet', region: 'surface' },
  open_mortar: { label: fixed('Mortar'), outcome: 'opens_sheet', region: 'surface' },
  open_work: { label: named, outcome: 'opens_working', region: 'surface', content: true },
  stay_up: { label: fixed("Stay up: costs a night's sleep"), outcome: 'spends_time', region: 'choices' },
  unthread_now: { label: named, outcome: 'opens_working', region: 'choices', content: true },

  open_grimoire: { label: fixed('Grimoire'), outcome: 'opens_sheet', region: 'bar' },
  open_calendar: { label: fixed('Calendar'), outcome: 'opens_sheet', region: 'bar' },
  open_window: { label: fixed('Window'), outcome: 'opens_sheet', region: 'bar' },
  open_jars: { label: fixed('Jar shelf'), outcome: 'opens_sheet', region: 'bar' },
  end_slot: { label: endLabel, outcome: 'spends_time', region: 'bar', passes: true },
  menu: { label: fixed('Menu'), outcome: 'goes', region: 'bar' },
  // In the bar a door's destination is its outcome, so the bare place name says what it does, and fits a phone's bar on
  // one line. Leaving something (a working, a walk-through's end) says "Back to the …" (`back_to_room`).
  to_back_room: { label: fixed('Back room'), outcome: 'goes', region: 'bar' },
  to_counter: { label: fixed('Counter'), outcome: 'goes', region: 'bar' },

  close: { label: fixed('Close'), outcome: 'goes', region: 'sheet' },
  make: { label: fixed('Make'), outcome: 'commits', region: 'sheet', content: true },
  bring_in: { label: (f) => String(f['verb']), outcome: 'commits', region: 'sheet', content: true },
  pay_with: { label: named, outcome: 'commits', region: 'sheet', content: true },
  wait_for: { label: named, outcome: 'spends_time', region: 'sheet', content: true },
  wait_go: { label: fixed('Wait'), outcome: 'spends_time', region: 'sheet' },
  not_yet: { label: fixed('Not yet'), outcome: 'goes', region: 'sheet' },
  keep_it: { label: fixed('Keep it'), outcome: 'goes', region: 'sheet' },
  let_it_go_sheet: { label: fixed('Yes, let it go'), outcome: 'commits', region: 'sheet' },
  tie_again: { label: fixed('Tie it again'), outcome: 'commits', region: 'sheet' },
  unthread_sheet: { label: named, outcome: 'commits', region: 'sheet', content: true, same: 'unthread' },
  end_slot_go: { label: endLabel, outcome: 'spends_time', region: 'sheet', passes: true },

  back_to_room: { label: (f) => `Back to the ${String(f['room'])}`, outcome: 'goes', region: 'working' },
  settle_on_it: { label: fixed('Settle on it'), outcome: 'commits', region: 'working' },
  tie_off: { label: fixed('Tie off'), outcome: 'commits', region: 'working' },
  unthread: { label: fixed('Unthread it'), outcome: 'commits', region: 'working' },
  seal: { label: fixed('Seal it'), outcome: 'commits', region: 'working' },
  light_bundle: { label: fixed('Light the bundle'), outcome: 'commits', region: 'working' },
  bind_bundle: { label: fixed('Bind the bundle'), outcome: 'commits', region: 'working' },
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

/** Marks `node` as a sheet: its controls sit in the sheet region and make one decision, and it is a dialog named by its
 * title. */
export function sheetOf<T extends HTMLElement>(node: T): T {
  node.setAttribute('role', 'dialog');
  node.setAttribute('aria-modal', 'true');
  const title = node.querySelector('.sheet-title, .sheet-head b, .wait-title')?.textContent;
  if (title) node.setAttribute('aria-label', title);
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
