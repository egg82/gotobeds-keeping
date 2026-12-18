// Every cut file the page draws with `sprite` has its size listed, and none is drawn at the 16 x 16 it falls back to
// without a word (#1190: eight of fifteen faces were, on the calendar, a third of their size). The art is never in git or CI,
// so this reads what the page can draw: each sprite call in src/ names its file outright, or is a site below that says where its
// ids come from, and each such source is walked here. A new site the table does not know, or one it knows that has gone, fails.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { SIZE, type Kind } from '../../../src/counter/art';
import { CROWD_FIGURES } from '../../../src/counter/room/chalk';
import { artOf } from '../../../src/counter/room/dressing';
import { propId } from '../../../src/counter/room/season';
import { depths } from '../../../src/counter/room/view';
import { LANE_SIZE } from '../../../src/front/lane';
import dressing from '../../../../gotobeds_app/content/data/room/dressing.json';
import villagers from '../../../../gotobeds_app/content/data/villagers.json';

const sized = (kind: string, id: string): boolean => kind === 'icons' || SIZE[`${kind}/${id}`] !== undefined; // icons are all 16 x 16, the fallback
const lit = (expr: string): string | null => /^'([^']*)'$/.exec(expr.trim())?.[1] ?? null;

interface Site { file: string; kind: string; id: string }
const files = readdirSync('src', { recursive: true, encoding: 'utf8' }).filter((f) => f.endsWith('.ts')).map((f) => `src/${f}`);
const source = new Map(files.map((f) => [f, readFileSync(f, 'utf8')]));
const sites: Site[] = [];
for (const [file, text] of source) {
  for (const m of text.matchAll(/\bsprite\(\s*(?:this\.)?doc,\s*([^,]+?),\s*([^,)]+?)\s*[,)]/g)) sites.push({ file, kind: m[1]!, id: m[2]! });
}
assert.ok(sites.length > 40, 'the scan would pass on no sprite calls');
assert.ok(sites.some((s) => lit(s.kind) !== null && lit(s.id) !== null), 'and on no literal ones');

/** Where the ids of a call that does not name its file come from, by the call's file, kind and id as written. */
const portrait = (kind: string, id: string): string => `${kind}|${id}`;
const SOURCES: Record<string, string> = {
  [portrait('src/backroom/wall.ts', "'faces'|ring.face")]: 'villagers',
  [portrait('src/counter/calendar.ts', "'faces'|who.portrait")]: 'villagers',
  [portrait('src/counter/portrait.ts', "'faces'|person.portrait")]: 'villagers',
  [portrait('src/grimoire/draw.ts', 'page.art.kind|page.art.id')]: 'grimoire',
  [portrait('src/backroom/wall.ts', "'rings'|ring.slack ? 'slack' : 'tight'")]: 'literals',
  [portrait('src/threading/draw/ring.ts', "'rings'|socketArt(ui.hand")]: 'sockets',
  [portrait('src/backroom/furniture.ts', "'room'|id")]: 'wrapped',
  [portrait('src/counter/room/furniture.ts', "'room'|id")]: 'wrapped',
  [portrait('src/counter/room/dressing.ts', 'kind|id')]: 'dressing',
  [portrait('src/counter/window/window.ts', 'kind|id')]: 'dressing',
  [portrait('src/counter/window/window.ts', "'scenery'|propId(p.id")]: 'fen',
  [portrait('src/counter/room/chalk.ts', "'scenery'|`crowd${i % CROWD_FIGURES}_${face}`")]: 'crowd',
  [portrait('src/counter/scene.ts', 'kind|art')]: 'shelf',
  [portrait('src/front/lane.ts', "'scenery'|id")]: 'lane',
};
const ICON_EXPR = /^(?:[\w.]+(?: \?\? [\w.[\]]+| \?\? '\w+')*)$/; // an icon id from the data: any expression, kind 'icons'
const dynamic = sites.filter((s) => lit(s.kind) === null || lit(s.id) === null);
const known = new Set<string>();
for (const s of dynamic) {
  const key = portrait(s.file, `${s.kind}|${s.id}`);
  if (lit(s.kind) === 'icons' && ICON_EXPR.test(s.id)) continue;
  assert.ok(key in SOURCES, `${s.file} draws a sprite whose file ${s.kind}, ${s.id} the test does not know the source of`);
  known.add(key);
}
for (const key of Object.keys(SOURCES)) assert.ok(known.has(key), `the table names a sprite call that is gone: ${key}`);

const wanted: [string, string, string][] = []; // [what asked for it, kind, id]
const want = (what: string, kind: string, id: string): number => wanted.push([what, kind, id]);

for (const s of sites) if (lit(s.kind) !== null && lit(s.id) !== null) want(s.file, lit(s.kind)!, lit(s.id)!);
for (const [file, text] of source) {
  for (const m of text.matchAll(/\bshelfButton\(doc, '(\w+)', '(\w+)'/g)) want(file, m[1]!, m[2]!);
  for (const m of text.matchAll(/\[('(?:icons|props|faces|rings|room|scenery)'), '(\w+)'\]/g)) want(file, lit(m[1]!)!, m[2]!);
}
for (const file of ['src/backroom/furniture.ts', 'src/counter/room/furniture.ts']) {
  for (const m of source.get(file)!.matchAll(/\broom\(doc, '(\w+)'/g)) want(file, 'room', m[1]!);
}
assert.ok(villagers.some((v) => v.portrait !== undefined) && villagers.length > 10, 'the cast is read');
for (const v of villagers) if (v.portrait !== undefined) want(`the portrait of ${v.id}`, 'faces', v.portrait);
for (const p of dressing.places) for (const o of p.options) if (o.prop !== null) want(`the piece ${o.prop}`, ...artOf(o.prop));
for (const season of [null, 'winter', 'green', 'harvest']) {
  for (const d of depths()) for (const p of d.props) want('a fen prop', 'scenery', propId(p.id, { season, weather: null }));
}
for (let i = 0; i < CROWD_FIGURES; i++) for (const face of ['up', 'left']) want('the crowd', 'scenery', `crowd${i}_${face}`);
for (const id of ['socket', 'socket_empty', 'socket_live', 'slack', 'tight']) want('a ring', 'rings', id);
const grimoire = source.get('src/grimoire/model.ts')!;
assert.ok(grimoire.includes("kind: 'faces'"), 'the grimoire draws portraits, which the cast above covers');

for (const [what, kind, id] of wanted) assert.ok(sized(kind as Kind, id), `${what} draws ${kind}/${id}, which has no size`);
assert.ok(wanted.length > 150, 'the check would pass on a short list');

const lane = source.get('src/front/lane.ts')!;
const laneIds = [...lane.matchAll(/\b(?:art|stand)\(doc, '(\w+)'/g), ...lane.matchAll(/\['(\w+)', -?\d+\]/g)].map((m) => m[1]!);
assert.ok(laneIds.length > 10, 'the lane scan found its sprites');
for (const id of laneIds) assert.ok(LANE_SIZE[id] !== undefined, `the lane draws scenery/${id}, which its table has no size for`);
