// The vocabulary itself keeps the rule's table-level parts: the outcome decides the place, and one word means one
// outcome. The drawn screens are held to it by render/actions.mjs. Each check is proved on a planted entry.
import assert from 'node:assert/strict';
import { ACTIONS, labelOf, type Action, type Outcome, type Region } from '../../src/actions/vocabulary';

/** Where each outcome may sit: next line in the slip's foot; decisions in the choices row, or inside the note, sheet or
 * working they belong to; spending time in the choices row or the bar (a sheet confirms it); panels from the bar, or
 * from their own object on the work surface; the back room's night work and renewals from its table and wall. */
const PLACES: Record<Outcome, Region[]> = {
  next_line: ['foot'],
  visitor_leaves: ['choices'],
  declines: ['choices', 'wall'],
  commits: ['choices', 'wall', 'sheet', 'working'],
  opens_working: ['choices', 'wall', 'surface'],
  spends_time: ['choices', 'bar', 'sheet'],
  opens_sheet: ['bar', 'surface'],
  goes: ['bar', 'sheet', 'working'],
};

function misplaced(actions: Record<string, Action>): string[] {
  return Object.entries(actions).filter(([, a]) => !PLACES[a.outcome].includes(a.region)).map(([id, a]) => `${id}: ${a.outcome} in ${a.region}`);
}

/** An action marked as the same as another must name one that exists, does the same thing, and sits elsewhere. */
function badSame(actions: Record<string, Action>): string[] {
  return Object.entries(actions).filter(([, a]) => a.same !== undefined).flatMap(([id, a]) => {
    const other = actions[a.same!];
    return other === undefined || other.outcome !== a.outcome || other.region === a.region ? [`${id}: same as ${a.same} does not hold`] : [];
  });
}

const SAMPLE = { who: 'W', remedy: 'R', slot: 'S', hours: 2, event: 'E', day: 'D', room: 'O', name: 'N' };

/** Words that name two outcomes. A content option's words are the content's own, so they are left out. */
function overloaded(actions: Record<string, Action>): string[] {
  const seen = new Map<string, [string, Outcome]>();
  const out: string[] = [];
  for (const [id, a] of Object.entries(actions)) {
    if (a.content === true) continue;
    const word = a.label(SAMPLE);
    const first = seen.get(word);
    if (first === undefined) seen.set(word, [id, a.outcome]);
    else if (first[1] !== a.outcome) out.push(`"${word}": ${first[0]} ${first[1]}, ${id} ${a.outcome}`);
  }
  return out;
}

const table: Record<string, Action> = ACTIONS;
assert.ok(Object.keys(table).length > 0);
assert.deepEqual(misplaced(table), []);
assert.deepEqual(overloaded(table), []);
assert.deepEqual(badSame(table), []);

assert.equal(misplaced({ ...table, go_on: { ...table['go_on']!, region: 'choices' } }).length, 1, 'an advance in the choices row is caught');
assert.equal(badSame({ ...table, note_hand_over: { ...table['note_hand_over']!, same: 'turn_down' } }).length, 1, 'a wrong same is caught');
assert.equal(overloaded({ ...table, passed_on: { label: () => 'Go on', outcome: 'goes', region: 'sheet' } }).length, 1,
  '"Go on" meaning anything but the next line is caught');

// Labels name content from fields, never from words the screen wrote.
assert.equal(labelOf('let_go', { who: 'Wilf' }), 'Let Wilf go');
assert.equal(labelOf('hand_over', { remedy: 'Sleep tea' }), 'Hand over the sleep tea');
assert.equal(labelOf('wait_offer', { event: 'The carter', day: 'Tuesday 3 February' }), 'Wait for the carter: Tuesday 3 February');
assert.equal(labelOf('sit', { hours: 1, place: 'stove' }), 'Sit by the stove for an hour');
assert.equal(labelOf('sit', { hours: 3, place: 'window' }), 'Watch the street for 3 hours');
assert.equal(labelOf('end_slot', { slot: 'Morning' }), 'End morning');
