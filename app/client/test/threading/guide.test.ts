// Which taps the threading surface lets through, guided and unguided, and the words the reading is shown in, over Kit's
// keeping as GET /api/threadings/kit_keeping serves it (captured by counter/fixtures/capture.py).
import assert from 'node:assert/strict';
import type { ThreadingView } from '../../src/api';
import { allows, currentStep, isTarget, type Action, type Hand } from '../../src/threading/guide';
import { emptyRing, readingOf, type Ring } from '../../src/threading/reading';
import { captionOf, goalOf, missLine, statusOf } from '../../src/threading/words';
import served from './fixtures/kit_keeping.json';

const kit = served as ThreadingView;
const guided = (ring: Ring, picked: string | null = null): Hand =>
  ({ ring, picked, guided: true, holds: false, locked: false, miss: null, step: currentStep(kit.guide, ring) });
const free = (ring: Ring, picked: string | null = null): Hand =>
  ({ ring, picked, guided: false, holds: kit.holds.includes(readingOf(kit, ring).verdict), locked: false, miss: null, step: null });
const pick = (charm: string): Action => ({ kind: 'pick', charm });
const place = (at: number): Action => ({ kind: 'place', at });

// Guided: only the step's charm, then only its place, then only the tie.
const empty = emptyRing(kit);
assert.equal(currentStep(kit.guide, empty), kit.guide[0]);
assert.deepEqual(kit.charms.map((c) => allows(guided(empty), pick(c.id))), [true, false, false, false]);
assert.equal(allows(guided(empty), place(0)), false, 'a place waits for its charm');
assert.equal(isTarget(guided(empty), pick('tooth')), true);
assert.equal(allows(guided(empty, 'tooth'), place(0)), true);
assert.equal(allows(guided(empty, 'tooth'), place(1)), false, 'only the step’s own place');
assert.equal(isTarget(guided(empty, 'tooth'), place(0)), true);
assert.equal(isTarget(guided(empty, 'tooth'), pick('tooth')), false, 'the charm in hand stops glowing; its place glows');
const first: Ring = ['tooth', null, null, null];
assert.equal(currentStep(kit.guide, first), kit.guide[1]);
assert.equal(allows(guided(first), { kind: 'lift', at: 0 }), false, 'nothing is taken back while the guide runs');
const full: Ring = ['tooth', 'bit', 'feather', 'grass'];
assert.equal(currentStep(kit.guide, full)?.act, 'commit');
assert.equal(allows(guided(full), { kind: 'commit' }), true);
assert.equal(allows({ ...guided(full), locked: true }, { kind: 'commit' }), false, 'a tied ring takes nothing more');

// Unguided: any unused charm, any empty place once a charm is in hand, lifting, clearing; the tie waits for a full ring.
assert.equal(allows(free(first), pick('tooth')), false, 'a charm already threaded');
assert.equal(allows(free(first), pick('feather')), true);
assert.equal(allows(free(first), place(1)), false);
assert.equal(allows(free(first, 'feather'), place(0)), false, 'a taken place');
assert.equal(allows(free(first, 'feather'), place(1)), true);
assert.equal(allows(free(first), { kind: 'lift', at: 0 }), true);
assert.equal(allows(free(first), { kind: 'lift', at: 1 }), false);
assert.equal(allows(free(first), { kind: 'commit' }), false);
assert.equal(allows(free(full), { kind: 'commit' }), true, 'a ring that holds fast can be tied off');
assert.equal(allows(free(['tooth', 'bit', 'grass', 'feather']), { kind: 'commit' }), false, 'a ring that frees Kit is greyed, not left to shake');
assert.equal(allows(free(['tooth', 'grass', 'bit', 'feather']), { kind: 'commit' }), false, 'a ring that holds nothing is greyed');
assert.equal(allows({ ...guided(full), holds: false }, { kind: 'commit' }), true, 'the guided First is as it was');
assert.equal(isTarget(free(empty), pick('tooth')), false, 'nothing glows unguided');

// The words: each charm says what it does now, and the goal reads from the verdict.
const held = readingOf(kit, full);
assert.deepEqual([0, 1, 3].map((i) => captionOf(kit, full, held, i)), ['names Kit', 'holds Kit', 'roots Kit']);
assert.equal(statusOf(kit, full, held), 'Kit held fast');
const freed: Ring = ['tooth', 'bit', 'grass', 'feather'];
assert.equal(captionOf(kit, freed, readingOf(kit, freed), 3), 'frees Kit');
assert.equal(statusOf(kit, freed, readingOf(kit, freed)), 'Kit freed');
const apart: Ring = ['bit', null, null, null];
assert.equal(captionOf(kit, apart, readingOf(kit, apart), 0), 'holds nothing');
assert.equal(captionOf(kit, apart, readingOf(kit, apart), 1), null);
assert.equal(statusOf(kit, empty, readingOf(kit, empty)), 'Kit not held', 'the guided First shows its starting reading');
assert.equal(goalOf(kit), 'Hold Kit.');

// What a greyed Tie off says: one line for a ring that frees the subject, one for a ring that holds nothing; none while a
// place is empty, when the ring holds, or on the guided First.
const lineOf = (ring: Ring, isGuided = false): string | null => missLine(kit, ring, readingOf(kit, ring), isGuided);
assert.equal(lineOf(freed), "As it's threaded, this ring frees Kit. Tie off once it holds fast.");
assert.equal(lineOf(['tooth', 'grass', 'bit', 'feather']), "As it's threaded, nothing holds Kit. Tie off once it holds fast.");
assert.equal(lineOf(full), null);
assert.equal(lineOf(freed, true), null);
// While a place is empty the line says so with the ring's own length, for a keeping and a knot alike, and hints at nothing.
const unguided = { ...kit, guide: [] };
const knot = { ...unguided, everyday: true };
const linesOf = (table: ThreadingView, ring: Ring, isGuided = false): string | null => missLine(table, ring, readingOf(table, ring), isGuided);
const wanting = '1 of the 4 places is still empty. Tie off once every place holds a charm.';
assert.equal(lineOf(['tooth', 'bit', 'grass', null]), wanting);
assert.equal(linesOf(knot, ['tooth', 'bit', 'grass', null]), wanting, 'a knot says it too');
assert.equal(linesOf(knot, ['tooth', 'bit', null, null]), '2 of the 4 places are still empty. Tie off once every place holds a charm.');
assert.equal(lineOf(empty), '4 of the 4 places are still empty. Tie off once every place holds a charm.');
assert.equal(linesOf(knot, ['tooth', 'bit', 'grass', null, null]), '2 of the 5 places are still empty. Tie off once every place holds a charm.', 'the count is the ring length');
assert.equal(linesOf(knot, full), null, 'a full knot is never greyed');
assert.equal(linesOf(knot, ['tooth', 'bit', 'grass', null], true), null, 'the guided First has its own words');
assert.equal(lineOf(full), null);

// The status reads a result only from a whole ring: an unguided ring with an empty place shows nothing.
const statusIn = (table: ThreadingView, ring: Ring): string | null => statusOf(table, ring, readingOf(table, ring));
assert.equal(statusIn(unguided, full), 'Kit held fast');
const gap: Ring = ['tooth', 'bit', 'feather', null];
assert.equal(statusIn(unguided, gap), null, 'no "held fast" with a place empty');
assert.equal(statusIn(unguided, empty), null);
assert.equal(statusIn(kit, gap), 'Kit held fast', 'the guided First is as it was');

// The goal line is the case's own where it has one; the built line keys on the field, not on what any text says.
assert.equal(goalOf({ ...kit, goal_line: 'Tie it to the post.' }), 'Tie it to the post.');
assert.equal(goalOf({ ...kit, goal_line: null }), 'Hold Kit.');
