// Which taps the threading surface lets through, guided and unguided, and the words the reading is shown in, over Kit's
// keeping as GET /api/threadings/kit_keeping serves it (captured by counter/fixtures/capture.py).
import assert from 'node:assert/strict';
import type { ThreadingView } from '../../src/api';
import { allows, currentStep, isTarget, type Action, type Hand } from '../../src/threading/guide';
import { emptyRing, readingOf, type Ring } from '../../src/threading/reading';
import { captionOf, goalOf, statusOf } from '../../src/threading/words';
import served from './fixtures/kit_keeping.json';

const kit = served as ThreadingView;
const guided = (ring: Ring, picked: string | null = null): Hand =>
  ({ ring, picked, guided: true, locked: false, step: currentStep(kit.guide, ring) });
const free = (ring: Ring, picked: string | null = null): Hand => ({ ring, picked, guided: false, locked: false, step: null });
const pick = (charm: string): Action => ({ kind: 'pick', charm });
const place = (at: number): Action => ({ kind: 'place', at });

// Guided: only the step's charm, then only its place, then only the tie.
const empty = emptyRing(kit);
assert.equal(currentStep(kit.guide, empty), kit.guide[0]);
assert.deepEqual(kit.charms.map((c) => allows(guided(empty), pick(c.id))), [true, false, false]);
assert.equal(allows(guided(empty), place(0)), false, 'a place waits for its charm');
assert.equal(isTarget(guided(empty), pick('tooth')), true);
assert.equal(allows(guided(empty, 'tooth'), place(0)), true);
assert.equal(allows(guided(empty, 'tooth'), place(1)), false, 'only the step’s own place');
assert.equal(isTarget(guided(empty, 'tooth'), place(0)), true);
assert.equal(isTarget(guided(empty, 'tooth'), pick('tooth')), false, 'the charm in hand stops glowing; its place glows');
const first: Ring = ['tooth', null];
assert.equal(currentStep(kit.guide, first), kit.guide[1]);
assert.equal(allows(guided(first), { kind: 'lift', at: 0 }), false, 'nothing is taken back while the guide runs');
const full: Ring = ['tooth', 'bit'];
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
assert.equal(allows(free(['tooth', 'feather']), { kind: 'commit' }), true, 'a ring that will not hold can still be tried');
assert.equal(isTarget(free(empty), pick('tooth')), false, 'nothing glows unguided');

// The words: each charm says what it does now, and the goal reads from the verdict.
const held = readingOf(kit, full);
assert.deepEqual([0, 1].map((i) => captionOf(kit, full, held, i)), ['names Kit', 'holds Kit']);
assert.equal(statusOf(kit, held), 'Kit held fast');
const grass = { id: 'grass', name: 'Fen grass', kind: 'root', names: null, asks: false, rule: 'Roots what the charms beside it name.' };
const rooted: ThreadingView = { ...kit, places: 3, charms: [...kit.charms, grass] };
const tied: Ring = ['tooth', 'bit', 'grass'];
assert.equal(captionOf(rooted, tied, readingOf(rooted, tied), 2), 'roots Kit', 'a later keeping\'s fen grass');
const freed: Ring = ['tooth', 'feather'];
assert.equal(captionOf(kit, freed, readingOf(kit, freed), 1), 'frees Kit');
assert.equal(statusOf(kit, readingOf(kit, freed)), 'Kit freed');
const apart: Ring = ['bit', null];
assert.equal(captionOf(kit, apart, readingOf(kit, apart), 0), 'holds nothing');
assert.equal(captionOf(kit, apart, readingOf(kit, apart), 1), null);
assert.equal(statusOf(kit, readingOf(kit, empty)), 'Kit not held');
assert.equal(goalOf(kit), 'Hold Kit.');
