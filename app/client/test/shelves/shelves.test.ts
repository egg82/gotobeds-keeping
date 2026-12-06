// Putting a shelf in order, from real API output: the shelves as found are out of order, a swap moves two jars and
// nothing else, the pencil's pieces meet only between jars whose marks follow on, and the order kept for the page
// session is used only while it still names the shelf's jars.
import assert from 'node:assert/strict';
import type { CommandResult } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { arranged, inOrder, stroke, swap } from '../../src/counter/shelves/order';
import emptyCounter from '../counter/fixtures/empty_counter.json';
import shelfClueFound from './fixtures/clue_found.json';

const shelves = counterFrom((emptyCounter as CommandResult).state).shelves;
assert.deepEqual(shelves.map((s) => s.id), ['front', 'ebba']);
const [front, ebba] = shelves as [typeof shelves[number], typeof shelves[number]];
assert.ok(shelves.every((s) => !inOrder(s.jars)), 'every shelf is found out of order');
assert.deepEqual(front.clue, [], 'the shelf by the door holds nothing');
assert.deepEqual(ebba.clue.map((l) => l.id), ['shelf_ebba_clue', 'shelf_ebba_copy']);

const sorted = [...ebba.jars].sort((a, b) => a.mark - b.mark);
assert.ok(inOrder(sorted));
assert.ok(!inOrder(swap(sorted, 0, 1)), 'one swap out of place is out of order');
assert.deepEqual(swap(swap(sorted, 2, 4), 2, 4), sorted, 'a swap undone is the order again');
assert.deepEqual(swap(sorted, 1, 1), sorted, 'putting a jar back where it was moves nothing');
const moved = swap(ebba.jars, 0, 3);
assert.deepEqual([moved[0], moved[3]], [ebba.jars[3], ebba.jars[0]]);
assert.deepEqual(moved.filter((_, i) => i !== 0 && i !== 3), ebba.jars.filter((_, i) => i !== 0 && i !== 3));

// The line falls from label to label: the right edge of one mark's piece is the left edge of the next one's.
const n = ebba.jars.length;
for (let k = 0; k + 1 < n; k++) assert.equal(stroke(k, n).to, stroke(k + 1, n).from);
assert.ok(stroke(0, n).from < stroke(n - 1, n).to, 'it falls, left to right');

assert.deepEqual(arranged(ebba.jars, undefined), ebba.jars, 'with nothing kept, the shelf is as found');
assert.deepEqual(arranged(ebba.jars, sorted.map((j) => j.id)), sorted, 'the order left earlier this session');
assert.deepEqual(arranged(ebba.jars, ['rue', 'nobody']), ebba.jars, 'a kept order that no longer names its jars is dropped');

// Seeing the clue is told to the server, which says so: the shelf is found until the clue is, and only a shelf with a clue can be.
assert.deepEqual(shelves.map((s) => s.found), [false, false]);
const found = counterFrom((shelfClueFound as CommandResult).state).shelves;
assert.deepEqual(found.map((s) => [s.id, s.found]), [['front', false], ['ebba', true]]);
