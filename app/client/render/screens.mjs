// The screens the action vocabulary's gate draws (render/actions.mjs), each from a captured fixture and the taps that
// reach it: the counter mid-story, mid-decision and resting; the wall; the sheets; the back room; each working and,
// where a guided First reaches it, its walk-through's end. Taps are by `data-action`, never by words.
import { readFileSync } from 'node:fs';

const load = (path) => JSON.parse(readFileSync(`test/${path}.json`, 'utf8'));
const stateOf = (path) => { const d = load(path); return d.state ?? d; };

/** Every screen's API: the counter's sheets and each working's table. A screen overrides `state` and `result`. */
export const ROUTES = {
  '/api/saves/1/end-slot-preview': load('counter/fixtures/end_slot_preview_morning'),
  '/api/saves/1/schedule': load('counter/fixtures/schedule/day_one'),
  '/api/saves/1/waitable': load('counter/fixtures/waitable_day_one'),
  '/api/saves/1/wait-preview': load('counter/fixtures/wait_preview_carter'),
  '/api/saves/1/grimoire': load('grimoire/fixtures/day_one'),
  '/api/achievements': { jars: [] },
  '/api/saves/1/cases/': load('diagnosis/fixtures/case_bryony'),
  '/api/threadings/': load('threading/fixtures/kit_keeping'),
  '/api/callings/': load('bottle/fixtures/wat_browband'),
  '/api/forgettings/': load('forgetting/fixtures/lettice_brother'),
  '/api/saves/1/unthreadings/': load('unthreading/fixtures/maud_nights'),
  '/api/saves/1/rings/': load('backroom/fixtures/kit_cord'),
};

/** A cart line as the API composes it, whole and dated. */
const cartLine = (id, text) => ({ id, speaker: { id: 'shop', name: 'The shop', portrait: null }, mood: 'neutral', spans: [{ text, style: null }], backdrop: null });
const horse = { id: 'horse_chestnuts', name: 'Horse chestnuts', icon: null };
const AT = { day: 30, month: 9, day_of_month: 30, weekday: 'wednesday', years_ahead: 0, feast: null, village_names: [], moon: 'new', events: [], closed: [], season: 'harvest', weather: 'clear' };
const NEXT = { ingredient: horse, day: AT, line: cartLine('cart_needs', "Needs horse chestnuts · Josiah's cart, Wednesday 30 September"), last: null };
const MISSED = { ingredient: horse, day: AT, line: cartLine('cart_missed', "Josiah's cart had horse chestnuts on Wednesday 30 September.") };
const MOVE = { source: 'lettice_son_walks', villager: { id: 'lettice', name: 'Lettice Crane', portrait: null }, remedy: { id: 'reed_salve', name: 'Salve for reed cuts' } };

/** The night's End sheet with its one lapse carrying the cart line, whole. */
const NIGHT = load('counter/fixtures/end_slot_preview_night_lapse');
const MISSED_NIGHT = { ...NIGHT, lapses: [{ ...NIGHT.lapses[0], cart_missed: MISSED }] };

/** A promise that lapsed, its note still up; and two due today that share the last camphor, on the morning's End sheet. */
const AMOS = { id: 'amos', name: 'Amos Rook', called: 'Amos', portrait: null };
const OINTMENT = { id: 'camphor_ointment', name: 'Camphor ointment' };
const LAPSED = { visit: 'amos_hands_chilblains', villager: AMOS, remedy: OINTMENT, due: AT };
const DUE = { visit: 'amos_hands_chilblains', villager: AMOS, remedy: OINTMENT, how: 'make' };
const MORNING = { ...load('counter/fixtures/end_slot_preview_morning'), ahead: [], lets_go: true, due_today_all: true };
const DUE_ONE = { ...MORNING, due_today: [DUE] };
const DUE_BOTH = { ...MORNING, due_today: [DUE, { ...DUE, visit: 'ivy_hands_chilblains', villager: { ...AMOS, id: 'ivy', name: 'Ivy Pask', called: 'Ivy' } }], due_today_all: false };

const read = { do: 'read' };
const tap = (action) => ({ do: 'tap', action });
const walk = { do: 'walk' };

export const SCREENS = [
  { name: 'first visit, she comes in', state: 'counter/fixtures/bryony_state', steps: [] },
  { name: 'first visit, mid-lines', state: 'counter/fixtures/bryony_state', steps: [tap('go_on'), tap('go_on')] },
  { name: 'first visit, guided decision', state: 'counter/fixtures/bryony_state', steps: [read] },
  { name: 'diagnosis decision', state: 'source/fixtures/bryony_at_counter', steps: [read] },
  { name: 'trade decision', state: 'counter/fixtures/josiah_day_two', steps: [read] },
  { name: 'ask decision', state: 'ask/fixtures/keep_gran_ask', steps: [read] },
  { name: 'terms decision', state: 'terms/fixtures/wat_terms_asked', steps: [read], terms: true },
  { name: 'terms asked from the wall', state: 'terms/fixtures/wat_terms_wall', steps: [read], terms: true, cue: true },
  { name: 'Bryony calls back for the tea set aside for her', state: 'counter/fixtures/owing/made', steps: [read] },
  { name: 'the tea made for Bryony: her note says when she calls back', state: 'make/fixtures/made_tea', steps: [read] },
  { name: 'the tea made for the shelf: the note sets one aside', state: 'make/fixtures/made_for_shelf', steps: [read] },
  { name: 'owed remedy on the shelf, nothing set aside', state: 'counter/fixtures/owing/shelf', steps: [read] },
  { name: 'owed remedy, not made', state: 'counter/fixtures/owing/unmade', steps: [read] },
  { name: 'wall note, a move offered', state: 'counter/fixtures/empty_counter', note: { move: MOVE }, steps: [] },
  { name: 'wall note, the next cart', state: 'counter/fixtures/empty_counter', note: { cart_next: NEXT }, steps: [] },
  { name: 'wall note, the cart missed', state: 'counter/fixtures/empty_counter', note: { cart_missed: MISSED }, steps: [] },
  { name: 'wall note, the book away', state: 'counter/fixtures/empty_counter', note: { book_away: AT }, steps: [] },
  { name: 'wall note, two hands', state: 'counter/fixtures/empty_counter', note: { asidable: true, declinable: true }, steps: [] },
  { name: 'wall note, every line at once', state: 'counter/fixtures/empty_counter', note: { move: MOVE, cart_next: NEXT, cart_missed: MISSED, book_away: AT }, steps: [] },
  { name: 'scene end', state: 'counter/fixtures/walk_scene', steps: [read] },
  { name: 'salt_jar_empty', state: 'make/fixtures/salt_jar', steps: [read] },
  { name: 'salt jar, after Wilf goes', state: 'make/fixtures/salt_jar', result: 'counter/fixtures/settled/after_wilf', steps: [read, tap('go_on')] },
  { name: 'resting, with a commission on the wall', state: 'counter/fixtures/empty_counter', steps: [] },
  { name: 'resting, the fullest stock', state: 'counter/fixtures/walked_day150_full_stock', steps: [] },
  { name: 'resting, the fullest stock, every place dressed', state: 'counter/fixtures/walked_day150_full_stock', dressed: true, steps: [] },
  { name: 'back room, every place dressed', state: 'backroom/fixtures/night_slack_kit', dressed: true, steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="renew_slip"]' }] },
  { name: 'resting, a wait offered', state: 'counter/fixtures/settled/after_wilf', steps: [] },
  { name: 'resting, the slot done', state: 'counter/fixtures/settled/slot_done', steps: [] },
  { name: 'resting, a commission due today', state: 'counter/fixtures/state_commission_due_today', steps: [] },
  { name: 'end of the slot', state: 'counter/fixtures/empty_counter', steps: [tap('end_slot')] },
  { name: 'wall note, a promise lapsed', state: 'counter/fixtures/empty_counter', lapsed: [LAPSED], steps: [] },
  { name: 'end of the slot, a promise due today', state: 'counter/fixtures/empty_counter', preview: DUE_ONE, steps: [tap('end_slot')] },
  { name: 'end of the slot, two promises due and one camphor', state: 'counter/fixtures/empty_counter', preview: DUE_BOTH, steps: [tap('end_slot')] },
  { name: 'end of the slot, a cart missed', state: 'counter/fixtures/empty_counter', preview: MISSED_NIGHT, steps: [tap('end_slot')] },
  { name: 'end of the slot, a ring gives way', state: 'counter/fixtures/empty_counter', preview: load('backroom/fixtures/end_slot_preview_ring_gives_way'), steps: [tap('end_slot')] },
  { name: 'a promised commission, asked before it is let go', state: 'terms/fixtures/wat_terms_taken', steps: [tap('let_it_go')] },
  { name: 'the end card', state: 'endcard/fixtures/nine_nights_over', covers: '.end-card', steps: [{ do: 'wait', for: '.end-card' }] },
  { name: 'calendar', state: 'counter/fixtures/empty_counter', steps: [tap('open_calendar'), { do: 'wait', for: '[data-action="wait_for"]' }] },
  { name: 'calendar, a rumour on the crowded day', state: 'counter/fixtures/state_day_six', schedule: load('counter/fixtures/schedule/day_six'), steps: [tap('open_calendar'), { do: 'wait', for: '[data-action="wait_for"]' }] },
  { name: 'calendar, a wait\'s costs', state: 'counter/fixtures/empty_counter', steps: [tap('open_calendar'), tap('wait_for'), { do: 'wait', for: '[data-action="wait_go"]' }] },
  { name: 'the offered wait\'s costs', state: 'counter/fixtures/settled/after_wilf', steps: [tap('wait_offer')] },
  { name: 'mortar', state: 'make/fixtures/eel_afternoon', steps: [tap('open_mortar')] },
  { name: 'mortar, asking who the tea is for', state: 'make/fixtures/tea_afternoon', steps: [tap('open_mortar')] },
  { name: 'supplies', state: 'source/fixtures/cart_afternoon', steps: [tap('open_supplies')] },
  { name: 'supplies, paying', state: 'source/fixtures/cart_afternoon', steps: [tap('open_supplies'), { ...tap('bring_in'), fill: '"verb":"Buy"' }, { do: 'wait', for: '[data-action="pay_with"]' }] },
  { name: 'grimoire', state: 'counter/fixtures/empty_counter', routes: { '/api/saves/1/grimoire': load('grimoire/fixtures/salted_eel') }, steps: [tap('open_grimoire')] },
  { name: 'window', state: 'counter/fixtures/empty_counter', steps: [tap('open_window')] },
  { name: 'shelves', state: 'counter/fixtures/empty_counter', steps: [tap('open_shelves')] },
  { name: 'back room', state: 'backroom/fixtures/night_at_wat', steps: [tap('to_back_room')] },
  { name: 'back room, a lapsed calling that stays', state: 'bottle/fixtures/lapsed_night', steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="let_it_go_slip"]' }] },
  { name: 'back room, a slack ring', state: 'backroom/fixtures/night_slack_kit', pastWeek: true, steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="renew"]' }] },
  { name: 'back room, six slack rings', state: 'backroom/fixtures/night_slack_kit', rings: 6, pastWeek: true, steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="renew"]' }] },
  { name: 'back room, a ring due this week on the night list', state: 'backroom/fixtures/night_slack_kit', steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="renew_slip"]' }] },
  { name: 'back room, a one-tap releasing', state: 'unthreading/fixtures/one_tap_night', steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="unthread_now"]' }] },
  { name: 'back room, a ring let out in part', state: 'unthreading/fixtures/maud_yesterday_night', steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="unthread_now"]' }] },
  { name: 'the ring sheet of a ring let out in part', state: 'unthreading/fixtures/maud_yesterday_night',
    steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="unthread_now"]' }, tap('unthread_now'), { do: 'wait', for: '.ring-sheet .ring-cord' }] },
  { name: 'the ring sheet of a renewal', state: 'backroom/fixtures/night_slack_kit', pastWeek: true,
    steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="renew"]' }, tap('renew'), { do: 'wait', for: '.ring-sheet .ring-cord' }] },
  { name: 'threading', state: 'backroom/fixtures/night_at_wat', steps: [tap('to_back_room'), tap('open_work')] },
  { name: 'diagnosis', state: 'counter/fixtures/bryony_state', steps: [read, tap('look_into_it')] },
  { name: 'diagnosis, the ring case', state: 'give_way/fixtures/wat_sedge_choice', routes: { '/api/saves/1/cases/wat_sedge_rings': load('give_way/fixtures/wat_sedge_case') },
    steps: [read, tap('look_into_it')] },
  { name: 'diagnosis, walked through', state: 'counter/fixtures/bryony_state', result: 'diagnosis/fixtures/serve_promised',
    steps: [read, tap('look_into_it'), walk] },
  { name: 'bottle', state: 'bottle/fixtures/call_night', steps: [tap('to_back_room'), tap('open_work')] },
  { name: 'forgetting', state: 'forgetting/fixtures/forget_night', steps: [tap('to_back_room'), tap('open_work')] },
  { name: 'unthreading', state: 'unthreading/fixtures/release_night', steps: [tap('to_back_room'), tap('open_work')] },
  { name: 'bottle, walked through', state: 'bottle/fixtures/call_night', result: 'bottle/fixtures/called',
    steps: [tap('to_back_room'), tap('open_work'), walk] },
  { name: 'forgetting, walked through', state: 'forgetting/fixtures/forget_night', result: 'forgetting/fixtures/forgotten',
    steps: [tap('to_back_room'), tap('open_work'), walk] },
  { name: 'introduce: the bar greyed at the opening', state: 'intro/fixtures/opening', steps: [],
    held: { end_slot: 'Bryony is still waiting at the counter.' } },
  { name: 'introduce: the first quiet moment, the notes on the wall lit', state: 'intro/fixtures/first_quiet', steps: [read] },
  { name: 'introduce: the wait for the cart, lit', state: 'intro/fixtures/waits', steps: [] },
  { name: 'introduce: a greyed calendar tapped early', state: 'intro/fixtures/opening', result: 'intro/fixtures/calendar_tapped',
    steps: [tap('open_calendar'), { do: 'wait', for: '[data-action="wait_for"]' }] },
  { name: 'unthreading, walked through', state: 'unthreading/fixtures/release_night', result: 'unthreading/fixtures/released',
    steps: [tap('to_back_room'), tap('open_work'), walk] },
];

/** Every place of the room's dressing holding its first piece: the room as full as the content can dress it. */
const DRESSED = Object.fromEntries(JSON.parse(readFileSync('../gotobeds_app/content/data/room/dressing.json', 'utf8')).places
  .map((p) => [p.id, p.options.find((o) => o.prop !== null)?.prop ?? null]));

/** The state a screen opens on: named, so the page goes straight to the counter rather than the opening. A screen with
 * `rings` hangs that many copies of its captured state's first ring, each under its own id (the fourth named "The ferryman's keeping", to show a name with an article): the most the wall holds. One
 * marked `dressed` has every place of the room dressed (DRESSED). One marked `pastWeek` has every slack ring's last night past
 * the week strip's week, so the night's work lists none of them and the wall's bar renews them. */
export function startState(screen) {
  const state = stateOf(screen.state);
  const hung = screen.rings === undefined ? state.wall : Array.from({ length: screen.rings }, (_, i) => ({ ...state.wall[0], ring: `${state.wall[0].ring}_${i}`, name: i === 3 ? "The ferryman's keeping" : state.wall[0].name }));
  const wall = screen.pastWeek === true ? hung.map((r) => (r.renewal === null ? r : { ...r, renewal: { ...r.renewal, night_work: false } })) : hung;
  const dressing = screen.dressed === true ? DRESSED : state.dressing;
  const ledger = screen.note === undefined ? state.ledger : [{ ...state.ledger[0], ...screen.note }, ...state.ledger.slice(1)];
  return { ...state, ledger, lapsed: screen.lapsed ?? state.lapsed, wall, dressing, you: { ...state.you, name: 'Ysolde', gender: 'she' }, opening: null };
}

export const resultOf = (screen) => (screen.result === undefined ? null : load(screen.result));
