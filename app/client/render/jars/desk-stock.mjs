// A real-browser check that a desk's counter keeps its tools in reach whatever the stock (the phone's twin is tall-stock.mjs):
// every ingredient and remedy in the content held, the salve with its note, with nobody at the counter and with a customer
// whose price card shares the space. At each size, at the normal and the largest text: Shelves, Supplies and Mortar stand
// where they stand with a small stock and each opens under a real click; the remedies run in columns; every tile can be
// scrolled whole into view with nothing over it; the wheel and the keyboard both reach the end; the foot fades only while
// there is more below; and a redrawn room keeps the scroll. The page is the built bundle with its API stubbed; planted
// breakages must each go red. Usage: npm run build && node render/jars/desk-stock.mjs
import { readFileSync } from 'node:fs';
import { build } from 'esbuild';
import { chromium } from 'playwright-core';
import { startState } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

const SIZES = [[1280, 720], [1280, 900], [1366, 768], [1440, 900], [1920, 1080]];
const TEXT = ['normal', 'larger'];
const TOOLS = ['open_shelves', 'open_supplies', 'open_mortar'];
const EDGE = 3; // how far inside a tile's corners the page is asked what it shows there
const content = (name) => JSON.parse(readFileSync(`../gotobeds_app/content/data/${name}.json`, 'utf8'));
const morning = startState({ state: 'source/fixtures/bryony_at_counter' });
const salve = morning.stock.find((s) => s.no_more && s.ebba_notes.length > 0);
const held = (kind) => ({ id, name, icon }) => (id === salve.id ? salve : { id, kind, name, icon, count: 3, no_more: false, ebba_notes: [] });
const FULL = [...content('ingredients').map(held('ingredient')), ...content('remedies').map(held('remedy'))];
const FEW = [FULL[0], FULL.at(-1)];
const CASES = [
  { name: 'nobody at the counter', counter: null, steps: [] },
  { name: 'a customer and her card', counter: { ...morning.counter, serve_hours: 1 }, steps: [{ do: 'read' }], card: true },
];
const prefs = (await build({ entryPoints: ['src/shell/prefs.ts'], bundle: true, format: 'iife', globalName: 'gbPrefs', write: false, logLevel: 'warning' })).outputFiles[0].text;

async function open(browser, at, stock, plant) {
  const page = await browser.newPage({ viewport: { width: SIZES[0][0], height: SIZES[0][1] } });
  const screen = { name: at.name, state: 'source/fixtures/bryony_at_counter', steps: at.steps };
  await stub(page, screen);
  await page.route('**/api/saves/1/state', (route) => route.fulfill({ json: { ...morning, counter: at.counter, stock } }));
  await reach(page, screen);
  await page.addStyleTag({ content: `*, *::before, *::after { animation: none !important; transition: none !important; } ${plant ?? ''}` });
  await page.addScriptTag({ content: prefs });
  return page;
}

/** Two frames: a resize is measured in the first, and what it changed is drawn by the second. */
const drawn = (page) => page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));

async function show(page, [width, height], size) {
  await page.setViewportSize({ width, height });
  await page.evaluate((s) => gbPrefs.choose(document.documentElement, 'size', s), size);
  await drawn(page);
}

/** Where each tool's centre is, and whether the page shows that tool there. */
const toolsAt = (page) => page.evaluate((ids) => ids.map((id) => {
  const b = document.querySelector(`.surface [data-action="${id}"]`);
  const r = b.getBoundingClientRect();
  const [x, y] = [(r.left + r.right) / 2, (r.top + r.bottom) / 2];
  return { id, x, y, hit: b.contains(document.elementFromPoint(x, y)) };
}), TOOLS);

/** Scrolls the stock's own box, and nothing round it, to each tile: the first that doesn't show whole. Also what the box looks like. */
function tiles({ edge }) {
  const box = document.querySelector('.stock');
  const list = [...box.querySelectorAll('.held')];
  const flame = document.querySelector('.surface > .candle-slot').getBoundingClientRect(); // it takes no taps, so a point can't find it
  const out = { count: list.length, hidden: null, columns: new Set([...box.querySelectorAll('.tray:last-child .held')].map((t) => Math.round(t.getBoundingClientRect().left))).size };
  for (const tile of list) {
    box.scrollTop += tile.getBoundingClientRect().bottom - box.getBoundingClientRect().bottom;
    const r = tile.getBoundingClientRect();
    const corners = [[r.left + edge, r.top + edge], [r.right - edge, r.top + edge], [r.left + edge, r.bottom - edge], [r.right - edge, r.bottom - edge]];
    const over = corners.map(([x, y]) => document.elementFromPoint(x, y)).find((e) => e === null || !tile.contains(e));
    if (out.hidden === null && r.right > flame.left && r.left < flame.right && r.bottom > flame.top) out.hidden = `the candle stands on ${tile.dataset.id}`;
    if (over !== undefined && out.hidden === null) out.hidden = `${tile.dataset.id} is behind ${over === null ? 'the edge of the screen' : over.className || over.tagName}`;
  }
  box.scrollTop = 0;
  return out;
}

const scroll = (page) => page.evaluate(() => {
  const box = document.querySelector('.stock');
  const s = getComputedStyle(box);
  const r = box.getBoundingClientRect();
  return { top: box.scrollTop, left: box.scrollHeight - box.clientHeight - box.scrollTop, fades: s.maskImage !== 'none', bar: s.scrollbarWidth !== 'none', x: r.left + r.width / 2, y: r.top + r.height / 2 };
});

/** The sign and the ways down: the fade at the top, the wheel and then the End key to the last tile, no fade there. */
async function scrolling(page) {
  await drawn(page);
  const top = await scroll(page);
  if (top.left <= 1) return top.fades ? 'the foot fades with nothing below it' : null;
  if (!top.fades || !top.bar) return 'more is below with no sign of it';
  await page.mouse.move(top.x, top.y);
  await page.mouse.wheel(0, 5000);
  await page.waitForFunction(() => { const b = document.querySelector('.stock'); return b.scrollTop + b.clientHeight >= b.scrollHeight - 1; }, null, { timeout: 1000 }).catch(() => undefined);
  await drawn(page);
  const end = await scroll(page);
  if (end.left > 1) return `the wheel stops ${Math.round(end.left)}px short of the last tile`;
  return end.fades ? 'the foot fades at the end of the list' : null;
}

async function keyboard(page) {
  await page.evaluate(() => { document.querySelector('.stock').scrollTop = 0; });
  for (let i = 0; i < 30 && !(await page.evaluate(() => document.activeElement?.classList.contains('stock'))); i++) await page.keyboard.press('Tab');
  await page.keyboard.press('End');
  await page.waitForTimeout(250);
  const end = await scroll(page);
  return end.top > 0 && end.left <= 1 ? null : 'Tab and End don\'t reach the last tile';
}

/** The Back room's door says its line by day, which draws the whole room again. */
async function redrawn(page) {
  const before = await page.evaluate(() => { const b = document.querySelector('.stock'); b.scrollTop = 60; b.dataset.old = ''; return b.scrollTop; });
  await drawn(page);
  await page.evaluate(() => document.querySelector('[data-action="to_back_room"]').click());
  await drawn(page);
  const after = await page.evaluate(() => { const b = document.querySelector('.stock'); return { top: b.scrollTop, fresh: b.dataset.old === undefined }; });
  if (!after.fresh) return 'the room was not drawn again, so the scroll was not tested';
  return before > 0 && after.top === before ? null : `a redraw moved the scroll from ${before} to ${after.top}`;
}

async function opens(page, tool) {
  await page.mouse.click(tool.x, tool.y);
  const opened = await page.waitForSelector('.sheet, .shelves-layer', { timeout: 1000 }).then(() => true, () => false);
  if (!opened) return `a click on ${tool.id} opens nothing`;
  await page.keyboard.press('Escape');
  await page.waitForSelector('.sheet, .shelves-layer', { state: 'detached', timeout: 1000 });
  return null;
}

/** The first way the page as shown breaks the ruling, or null; `still` is where the tools stand with a small stock. */
async function broken(page, at, size, still) {
  const tools = await toolsAt(page);
  const covered = tools.find((t) => !t.hit);
  if (covered !== undefined) return `${covered.id} can't be clicked`;
  const moved = tools.find((t, i) => Math.abs(t.x - still[i].x) > 1 || Math.abs(t.y - still[i].y) > 1);
  if (moved !== undefined) return `${moved.id} moved`;
  const seen = await page.evaluate(tiles, { edge: EDGE });
  if (seen.count !== FULL.length) return `drew ${seen.count} tiles, not the ${FULL.length} of the fullest stock`;
  if (seen.hidden !== null) return seen.hidden;
  if (size === 'normal' && seen.columns < 2) return 'the remedies run in one column';
  if (at.card && !(await page.evaluate(() => document.querySelector('.surface > .trade-card')?.checkVisibility()))) return 'no card is on the counter top';
  const way = await scrolling(page);
  if (way !== null) return way;
  for (const tool of tools) { const shut = await opens(page, tool); if (shut !== null) return shut; }
  return null;
}

/** Where the tools stand with a small stock and nobody in, by size and text. */
async function small(browser) {
  const page = await open(browser, CASES[0], FEW);
  const out = {};
  for (const size of SIZES) for (const text of TEXT) {
    await show(page, size, text);
    if ((await scroll(page)).fades) throw new Error('the small stock fades at its foot');
    out[`${size} ${text}`] = await toolsAt(page);
  }
  await page.close();
  return out;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const still = await small(browser);

/** Every size and text with the fullest stock, then the keyboard and a redraw: [line, ok] each. */
async function walk(at) {
  const out = [];
  const page = await open(browser, at, FULL);
  for (const size of SIZES) for (const text of TEXT) {
    await show(page, size, text);
    const found = await broken(page, at, text, still[`${size} ${text}`]);
    out.push([`${size.join(' by ')}, ${text} text, ${at.name}: ${found ?? 'ok'}`, found === null]);
  }
  for (const [name, check] of [['by keyboard', keyboard], ['after a redraw', redrawn]]) {
    const found = await check(page);
    out.push([`${name}, ${at.name}: ${found ?? 'ok'}`, found === null]);
  }
  await page.close();
  return out;
}

const PLANTS = [
  ['the stock as tall as its tiles, the tools under it', 0, '.surface { grid-template-rows: auto auto !important; } .stock { max-height: none !important; overflow: visible !important; }'],
  ['the stock clipped', 0, '.stock { overflow: hidden !important; }'],
  ['no sign of more', 0, '.stock { mask-image: none !important; }'],
  ['one column of remedies', 0, '.held-list { grid-template-columns: minmax(0, 1fr) !important; }'],
  ['the card laid over the stock', 1, '.surface > .stock { margin-right: 0 !important; }'],
  ['the candle standing on the last tiles', 0, '.surface > .candle-slot { height: 60% !important; }'],
];
async function planted([name, at, css]) {
  const page = await open(browser, CASES[at], FULL, css);
  await show(page, SIZES[1], 'normal');
  const caught = await broken(page, CASES[at], 'normal', still[`${SIZES[1]} normal`]);
  await page.close();
  return [[`plant "${name}": ${caught === null ? 'MISSED' : `caught (${caught})`}`, caught !== null]];
}

const results = (await Promise.all([...CASES.map(walk), ...PLANTS.map(planted)])).flat();
await browser.close();
for (const [line] of results) console.log(line);
process.exit(results.every(([, ok]) => ok) ? 0 : 1);
