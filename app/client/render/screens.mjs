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
  '/api/saves/1/grimoire': load('grimoire/fixtures/day_one'),
  '/api/achievements': { jars: [] },
  '/api/cases/': load('diagnosis/fixtures/case_bryony'),
  '/api/threadings/': load('threading/fixtures/kit_keeping'),
  '/api/callings/': load('bottle/fixtures/first'),
  '/api/forgettings/': load('forgetting/fixtures/first'),
  '/api/saves/1/unthreadings/': load('unthreading/fixtures/first'),
};

const read = { do: 'read' };
const tap = (action) => ({ do: 'tap', action });
const walk = { do: 'walk' };

export const SCREENS = [
  { name: 'first visit, the account book', state: 'counter/fixtures/bryony_state', steps: [] },
  { name: 'first visit, mid-lines', state: 'counter/fixtures/bryony_state', steps: [tap('close_book'), tap('go_on')] },
  { name: 'first visit, guided decision', state: 'counter/fixtures/bryony_state', steps: [read] },
  { name: 'diagnosis decision', state: 'source/fixtures/bryony_at_counter', steps: [read] },
  { name: 'trade decision', state: 'counter/fixtures/josiah_day_two', steps: [read] },
  { name: 'ask decision', state: 'ask/fixtures/keep_gran_ask', steps: [read] },
  { name: 'terms decision', state: 'terms/fixtures/wat_terms_asked', steps: [read] },
  { name: 'owed remedy, made', state: 'counter/fixtures/owing/made', steps: [read] },
  { name: 'the tea made, Bryony away: the note hands it over', state: 'make/fixtures/made_tea', steps: [read] },
  { name: 'owed remedy, not made', state: 'counter/fixtures/owing/unmade', steps: [read] },
  { name: 'scene end', state: 'counter/fixtures/walk_scene', steps: [read] },
  // The known violation: a wait offered inside a visit, beside letting the visitor go. #349 takes the wait out of the
  // visit; its PR flips this strict mark.
  { name: 'salt_jar_empty', state: 'make/fixtures/salt_jar_offers_wait', steps: [read], xfail: '#349', expect: 'wait_offer and let_go both: visitor_leaves' },
  { name: 'resting, with a commission on the wall', state: 'counter/fixtures/empty_counter', steps: [] },
  { name: 'resting, the slot\'s last hour', state: 'counter/fixtures/idle/last_hour', steps: [] },
  { name: 'resting, a commission due today', state: 'counter/fixtures/state_commission_due_today', steps: [] },
  { name: 'end of the slot', state: 'counter/fixtures/empty_counter', steps: [tap('end_slot')] },
  { name: 'sitting the slot out', state: 'counter/fixtures/idle/last_hour', steps: [tap('sit_out')] },
  { name: 'calendar', state: 'counter/fixtures/empty_counter', steps: [tap('open_calendar'), { do: 'wait', for: '[data-action="wait_for"]' }] },
  { name: 'calendar, a wait\'s costs', state: 'counter/fixtures/empty_counter', steps: [tap('open_calendar'), tap('wait_for')] },
  { name: 'days gone by', state: 'counter/fixtures/empty_counter', result: 'counter/fixtures/wait_for_carter_result',
    steps: [tap('open_calendar'), tap('wait_for'), tap('wait_go'), { do: 'wait', for: '.passed-sheet' }] },
  { name: 'the offered wait\'s costs', state: 'make/fixtures/salt_jar_offers_wait', steps: [read, tap('wait_offer')] },
  { name: 'mortar', state: 'make/fixtures/eel_afternoon', steps: [tap('open_mortar')] },
  { name: 'supplies', state: 'source/fixtures/cart_afternoon', steps: [tap('open_supplies')] },
  { name: 'grimoire', state: 'counter/fixtures/empty_counter', steps: [tap('open_grimoire')] },
  { name: 'window', state: 'counter/fixtures/empty_counter', steps: [tap('open_window')] },
  { name: 'shelves', state: 'counter/fixtures/empty_counter', steps: [tap('open_shelves')] },
  { name: 'back room', state: 'backroom/fixtures/night_at_wat', steps: [tap('to_back_room')] },
  { name: 'back room, a slack ring', state: 'backroom/fixtures/night_slack_kit', steps: [tap('to_back_room'), { do: 'wait', for: '[data-action="renew"]' }] },
  { name: 'threading', state: 'backroom/fixtures/night_at_wat', steps: [tap('to_back_room'), tap('open_work')] },
  { name: 'diagnosis', state: 'counter/fixtures/bryony_state', steps: [read, tap('look_into_it')] },
  { name: 'diagnosis, walked through', state: 'counter/fixtures/bryony_state', result: 'diagnosis/fixtures/serve_promised',
    steps: [read, tap('look_into_it'), walk] },
  { name: 'bottle', state: 'bottle/fixtures/call_night', steps: [tap('to_back_room'), tap('open_work')] },
  { name: 'forgetting', state: 'forgetting/fixtures/forget_night', steps: [tap('to_back_room'), tap('open_work')] },
  { name: 'unthreading', state: 'unthreading/fixtures/release_night', steps: [tap('to_back_room'), tap('open_work')] },
  { name: 'bottle, walked through', state: 'bottle/fixtures/call_night', result: 'bottle/fixtures/called',
    steps: [tap('to_back_room'), tap('open_work'), walk] },
  { name: 'forgetting, walked through', state: 'forgetting/fixtures/forget_night', result: 'forgetting/fixtures/forgotten',
    steps: [tap('to_back_room'), tap('open_work'), walk] },
  { name: 'unthreading, walked through', state: 'unthreading/fixtures/release_night', result: 'unthreading/fixtures/released',
    steps: [tap('to_back_room'), tap('open_work'), walk] },
];

/** The state a screen opens on: named, so the page goes straight to the counter rather than the opening. */
export function startState(screen) {
  const state = stateOf(screen.state);
  return { ...state, you: { ...state.you, name: 'Ysolde', gender: 'she' }, opening: null };
}

export const resultOf = (screen) => (screen.result === undefined ? null : load(screen.result));
