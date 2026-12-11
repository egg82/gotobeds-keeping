// A real-browser check of the counter's phone layout: the portrait's whole face sits inside its frame, and the window
// is big enough to read a causeway post and a figure on, two figures at one post are two shapes in the window, and the
// stove stands on the room's wall (the band beside the ledger, or the phone's strip), in its corner beside the door, a stove's width in from its edge,
// clear of every control, the window, the portrait and the talk. The page is the built bundle with its API and art stubbed in
// the browser, so it needs no server and no bought art. Usage: npm run build && node render/phone-counter.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { deflateSync, crc32 } from 'node:zlib';
import { chromium } from 'playwright-core';

const WIDTHS = [[360, 780], [390, 844]];
const DESKTOP = [1440, 900];
const MIN_WINDOW = 100; // CSS px a side: the least that shows a post and Ebba's figure at a glance (the old window was 56 and 84)
const FACE = [46, 48]; // bryony's cut size in art pixels (src/counter/art.ts)
const state = JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8'));
state.you = { ...state.you, name: 'Ysolde', gender: 'she' }; // a named save skips the opening and goes straight to the counter
state.opening = null;
// A mixed run on the door: two moved, two still, so a still reading drawn long can be told from a moved one.
state.chalk.readings = state.chalk.readings.map((r, i) => ({ ...r, stuck: i >= 2 }));
state.chalk.weeks_stuck = 2;
state.chalk.seen = true;

function png(w, h, shade = 0x90) {
  const chunk = (type, data) => {
    const body = Buffer.concat([Buffer.from(type), data]);
    const out = Buffer.alloc(body.length + 8);
    out.writeUInt32BE(data.length, 0); body.copy(out, 4); out.writeUInt32BE(crc32(body), body.length + 4);
    return out;
  };
  const head = Buffer.alloc(13);
  head.writeUInt32BE(w, 0); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = 2;
  const rows = Buffer.alloc((w * 3 + 1) * h, shade);
  for (let y = 0; y < h; y++) rows[y * (w * 3 + 1)] = 0;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', head), chunk('IDAT', deflateSync(rows)), chunk('IEND', Buffer.alloc(0))]);
}

const FIGURE = [17, 30]; // scenery/figure's cut size in art pixels (src/counter/art.ts)
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const JSON_BODIES = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': state, '/api/me': { account: true } };

async function stub(page) {
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname === '/assets/faces/bryony.png') return route.fulfill({ contentType: 'image/png', body: png(...FACE) });
    if (pathname === '/assets/scenery/figure.png') return route.fulfill({ contentType: 'image/png', body: png(...FIGURE, 0xff) });
    if (pathname in JSON_BODIES) return route.fulfill({ json: JSON_BODIES[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
}

/** What the page drew: the frame's content box, the face and its image, and the window. */
function measure() {
  const box = (e) => { const r = e.getBoundingClientRect(); return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, w: r.width, h: r.height }; };
  const frame = document.querySelector('.portrait');
  const style = getComputedStyle(frame);
  const pad = (side) => parseFloat(style[`padding${side}`]);
  const f = box(frame);
  const content = { left: f.left + pad('Left'), top: f.top + pad('Top'), right: f.right - pad('Right'), bottom: f.bottom - pad('Bottom') };
  const img = document.querySelector('.portrait .face img');
  return { content, face: box(document.querySelector('.portrait .face')), img: box(img), natural: [img.naturalWidth, img.naturalHeight], win: box(document.querySelector('.win')) };
}

/** The reasons a measured counter breaks the rule, empty when it keeps it. */
function violations(m) {
  const out = [];
  for (const [name, b] of [['face', m.face], ['image', m.img]]) {
    if (b.left < m.content.left - 0.5 || b.top < m.content.top - 0.5 || b.right > m.content.right + 0.5 || b.bottom > m.content.bottom + 0.5) out.push(`${name} spills out of the portrait frame`);
  }
  if (m.natural[0] === 0) out.push('the face image never loaded');
  if (Math.min(m.win.w, m.win.h) < MIN_WINDOW) out.push(`window is ${Math.round(m.win.w)}x${Math.round(m.win.h)}, under ${MIN_WINDOW}`);
  return out;
}

async function counterAt(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.portrait .face img');
  await page.waitForFunction(() => document.querySelector('.portrait .face img')?.complete);
  if (plant) { await page.addStyleTag({ content: plant }); await page.waitForTimeout(50); }
  const got = await page.evaluate(measure);
  await page.close();
  return got;
}

/** The window's pixels with the server naming `figures`, the fog and the weather held still. */
async function windowWith(browser, [width, height], figures, plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page);
  state.figures = figures;
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.win .view .fog');
  await page.addStyleTag({ content: `*{animation:none !important;transition:none !important}${plant ?? ''}` });
  await page.waitForFunction(() => [...document.querySelectorAll('.win .figure img')].every((i) => i.complete));
  const drawn = await page.locator('.win .figure').count();
  const shot = await page.locator('.win').screenshot();
  await page.close();
  state.figures = [];
  return { drawn, shot };
}

/** The reasons the window with two figures at post 3 does not differ from the one with a single figure there. */
async function twoFigures(browser, size, plant) {
  const one = await windowWith(browser, size, [3], plant);
  const two = await windowWith(browser, size, [3, 3], plant);
  const out = [];
  if (one.drawn !== 1 || (plant === undefined && two.drawn !== 2)) out.push(`drew ${one.drawn} and ${two.drawn} figures for one and two`);
  if (one.shot.equals(two.shot)) out.push('two figures at one post look the same as one');
  return out;
}

/** The reasons the stove overlaps something the player reads or presses, or leaves the room's wall. */
async function stoveClear(browser, size, plant) {
  const page = await browser.newPage({ viewport: { width: size[0], height: size[1] } });
  await stub(page);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.portrait .face img');
  await page.waitForTimeout(300);
  if (plant) await page.addStyleTag({ content: plant });
  const got = await page.evaluate(() => {
    const box = (e) => e.getBoundingClientRect();
    const s = box(document.querySelector('.stove'));
    const room = box(document.querySelector('.counter .band-top'));
    const hit = (a) => { const b = box(a); return a.offsetParent !== null && a.getClientRects().length > 0 && s.left < b.right && b.left < s.right && s.top < b.bottom && b.top < s.bottom; };
    const over = [...document.querySelectorAll('.counter button, .portrait, .win, .plaque, .slip, .candle-slot, .stock .item')].filter(hit).map((e) => e.className.split(' ')[0] || e.tagName);
    return { over, inside: s.left >= room.left && s.right <= room.right && s.top >= room.top && s.bottom <= room.bottom, size: [s.width, s.height], gap: room.right - s.right, shown: getComputedStyle(document.querySelector('.stove')).display !== 'none' };
  });
  await page.close();
  const out = got.over.map((c) => `the stove overlaps ${c}`);
  if (!got.inside) out.push('the stove leaves the room\'s wall');
  if (got.size[0] === 0 || !got.shown) out.push('the stove is not drawn');
  if (got.gap < got.size[0]) out.push('the stove sits against the room\'s edge, under its own width in');
  return out;
}

/** The reasons the water mark is not told where this width tells it: in the day strip on a phone, whose window is too small
 * to read the door, and on the church door of a wide screen's window. Both come from the state's `chalk`. */
async function markTold(browser, size, plant) {
  const page = await browser.newPage({ viewport: { width: size[0], height: size[1] } });
  await stub(page);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.portrait .face img');
  if (plant) await page.addStyleTag({ content: plant });
  const got = await page.evaluate(() => {
    const shown = (e) => e !== null && e.offsetParent !== null && e.getClientRects().length > 0;
    const water = document.querySelector('.plaque .water');
    const door = document.querySelector('.win .church-door');
    return { water: shown(water) ? water.textContent : null, strokes: shown(door) ? [...door.querySelectorAll('.stroke')].map((s) => ({ still: s.classList.contains('short'), width: s.getBoundingClientRect().width })) : null, label: door === null ? null : door.getAttribute('aria-label'),
      crowd: [...document.querySelectorAll('.win .crowd')].filter(shown).map((c) => c.classList.contains('waiting') ? 'waiting' : 'passing') };
  });
  await page.close();
  const n = state.chalk.weeks_stuck, week = n === 0 ? 'moved last time' : n === 1 ? 'stuck last time' : `stuck ${n} Saturdays running`;
  const out = [];
  if (size[0] < DESKTOP[0]) {
    if (got.water === null || !got.water.startsWith(`Water mark: ${week}`)) out.push('the day strip does not say how the week reads');
  } else {
    if (got.strokes === null || got.strokes.length !== state.chalk.readings.length) out.push('the church door does not draw a stroke per reading');
    else {
      const wrong = got.strokes.some((s, i) => s.still !== state.chalk.readings[i].stuck);
      const longest = Math.max(...got.strokes.filter((s) => s.still).map((s) => s.width)), shortest = Math.min(...got.strokes.filter((s) => !s.still).map((s) => s.width));
      if (wrong || !(longest < shortest)) out.push('the church door does not draw a still reading shorter than a moved one');
    }
    if (got.label !== `Water mark: ${week}`) out.push('the church door does not say how the week reads');
    if (got.crowd.join() !== state.chalk.crowd.join()) out.push('the window does not show who is at the door');
  }
  return out;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of WIDTHS) {
  const real = violations(await counterAt(browser, size));
  console.log(`${size[0]} wide: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  if (real.length > 0) failed = true;
  // The old layout, put back: a face drawn 48 art pixels across in a 32-pixel frame, and the small window.
  const plants = { 'face wider than its frame': '.portrait .face { width: 144px !important; height: 144px !important; }', 'window too small': '.win { width: 56px !important; height: 56px !important; }' };
  for (const [name, css] of Object.entries(plants)) {
    const caught = violations(await counterAt(browser, size, css));
    console.log(`${size[0]} wide, plant "${name}": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
    if (caught.length === 0) failed = true;
  }
}
for (const size of [...WIDTHS, DESKTOP]) {
  const real = await twoFigures(browser, size);
  console.log(`${size[0]} wide, two figures at one post: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  const caught = await twoFigures(browser, size, '.view .figure + .figure { display: none; }');
  console.log(`${size[0]} wide, plant "second figure not drawn": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
  if (real.length > 0 || caught.length === 0) failed = true;
}
for (const size of [...WIDTHS, DESKTOP]) {
  const real = await stoveClear(browser, size);
  console.log(`${size[0]} wide, stove clear of the controls: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  const caught = await stoveClear(browser, size, '.stove { position: absolute !important; left: 0 !important; top: 0 !important; } .rm-corner { left: 0 !important; right: auto !important; }');
  const flush = await stoveClear(browser, size, '.rm-door { display: none !important; } .rm-corner { right: 0 !important; }');
  console.log(`${size[0]} wide, plant "stove flush with the edge": ${flush.length > 0 ? 'caught' : 'MISSED'}`);
  const hidden = await stoveClear(browser, size, '.stove { display: none !important; }');
  console.log(`${size[0]} wide, plant "stove not drawn": ${hidden.length > 0 ? 'caught' : 'MISSED'}`);
  console.log(`${size[0]} wide, plant "stove over the portrait and window": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
  if (real.length > 0 || caught.length === 0 || flush.length === 0 || hidden.length === 0) failed = true;
}
/** The reasons the day's header has a water-mark row, or lacks one, for a shop whose first reading is (`seen`) or is not yet in. */
async function markRow(browser, size, seen, serves) {
  state.chalk.seen = serves;
  const page = await browser.newPage({ viewport: { width: size[0], height: size[1] } });
  await stub(page);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.portrait .face img');
  const rows = await page.evaluate(() => document.querySelectorAll('.plaque .water').length);
  await page.close();
  state.chalk.seen = true;
  return rows > 0 === seen ? [] : [seen ? 'the header has no water-mark row once a reading is in' : 'the header has a water-mark row before any reading'];
}
for (const size of [WIDTHS[1], DESKTOP]) {
  const real = await markRow(browser, size, false, false);
  console.log(`${size[0]} wide, no water-mark row before the first reading: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  const caught = await markRow(browser, size, false, true);
  console.log(`${size[0]} wide, plant "row drawn before the first reading": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
  if (real.length > 0 || caught.length === 0) failed = true;
}
for (const size of [WIDTHS[1], DESKTOP]) {
  const real = await markTold(browser, size);
  console.log(`${size[0]} wide, the water mark told: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  const caught = await markTold(browser, size, size[0] < DESKTOP[0] ? '.plaque .water { display: none !important; }' : '.church-door, .crowd { display: none !important; }');
  console.log(`${size[0]} wide, plant "water mark not shown": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
  if (real.length > 0 || caught.length === 0) failed = true;
}
{
  const drawnLong = await markTold(browser, DESKTOP, '.church-door .stroke.short { width: 100% !important; }');
  console.log(`${DESKTOP[0]} wide, plant "a still reading drawn long": ${drawnLong.length > 0 ? 'caught' : 'MISSED'}`);
  if (drawnLong.length === 0) failed = true;
}
await browser.close();
process.exit(failed ? 1 : 0);
