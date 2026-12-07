// The room's dressing as the page draws it (counter/room/dressing.ts): the server's piece for a place, or its fallback
// before there is a save; null draws nothing; the two cups are one mug set down twice. Every piece the content can name
// is a cut file the page knows the size of, so a typo in the data never draws an empty box.
import assert from 'node:assert/strict';
import { SIZE } from '../../src/counter/art';
import { artOf, pieceAt, placed } from '../../src/counter/room/dressing';
import { drawCounterThings, drawFurniture } from '../../src/counter/room/furniture';
import { drawBackFurniture, drawTableThings } from '../../src/backroom/furniture';
import content from '../../../gotobeds_app/content/data/room/dressing.json';
import { FakeDocument, asDoc, asDom, asFake, type FakeElement } from '../dom';

assert.equal(pieceAt({ 'corner.chair': 'chair_back' }, 'corner.chair', 'chair_side'), 'chair_back');
assert.equal(pieceAt({ 'corner.chair': null }, 'corner.chair', 'chair_side'), null, 'null is nothing, not the fallback');
assert.equal(pieceAt({}, 'corner.chair', 'chair_side'), 'chair_side', 'a place the state does not name draws its fallback');
assert.equal(pieceAt(null, 'corner.chair', 'chair_side'), 'chair_side', 'before a save, the fallback');

const doc = new FakeDocument();
assert.deepEqual(placed(asDoc(doc), { 'wall.jar': null }, 'wall.jar', 'linctus_jar', 'jars'), []);
const cups = placed(asDoc(doc), { 'counter.cups': 'two_cups' }, 'counter.cups', null, 'stand jars').map(asFake);
assert.equal(cups.length, 1);
const mugs = cups[0]!.all().filter((e) => e.tag === 'img').map((e) => String(Reflect.get(e, 'src')));
assert.deepEqual(mugs, ['/assets/room/mug.png', '/assets/room/mug.png'], 'the two cups are the one mug, twice');
assert.equal(cups[0]!.dataset['piece'], 'two_cups');

const pieces = new Set<string>();
for (const p of content.places) for (const o of p.options) if (o.prop !== null) pieces.add(o.prop);
assert.ok(pieces.size > 10, 'the check would pass on no pieces');
for (const piece of pieces) {
  const [kind, id] = artOf(piece);
  // Icons are all 16 x 16, the size `sprite` falls back to; every other kind's size is listed.
  assert.ok(kind === 'icons' || SIZE[`${kind}/${id}`] !== undefined, `the page knows no art for the piece ${piece}`);
}

// Every place the content dresses is one the page draws: a piece for each, read back off the drawn room.
const every = Object.fromEntries(content.places.map((p) => [p.id, p.options.find((o) => o.prop !== null)?.prop ?? null]));
const stove = doc.createElement('span');
const drawn: FakeElement[] = [drawFurniture(asDoc(doc), asDom(stove), every), drawCounterThings(asDoc(doc), every),
  drawBackFurniture(asDoc(doc), every), drawTableThings(asDoc(doc), every)].map(asFake);
const places = new Set(drawn.flatMap((e) => e.all()).map((e) => e.dataset['place']).filter((p) => p !== undefined));
const sill = content.places.find((p) => p.id === 'window.sill');
assert.ok(sill !== undefined, 'the sill is dressed (counter/window/window.ts draws it from the state)');
assert.deepEqual([...places].sort(), content.places.map((p) => p.id).filter((p) => p !== 'window.sill').sort());
