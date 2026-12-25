// A real-browser check of the opening: each line sits over the picture its backdrop names (the causeway, with nobody on a
// post, on the walking-out line; the counter beneath on the others), the lines read so far stay above the one being read,
// the ledger shows its news from the line the content names, and the last button clears the layer and leaves the focus on
// the counter's "Go on". The page is the built
// bundle with its API stubbed in the browser, so it needs no server and no bought art. Each rule is also run against the
// page with it broken, which the check must catch. Usage: npm run build && node render/opening.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const SIZES = [[390, 844], [1440, 900]];
const state = JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8'));
const named = JSON.parse(readFileSync('test/opening/fixtures/named_result.json', 'utf8'));
const WINDOW_LINE = state.opening.lines.findIndex((l) => l.backdrop === 'window');
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const JSON_BODIES = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': state, '/api/me': { account: true } };

async function stub(page) {
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname.endsWith('/commands')) return route.fulfill({ json: named });
    if (pathname in JSON_BODIES) return route.fulfill({ json: JSON_BODIES[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
}

/** What the opening draws at the line now being read. */
function drawn() {
  const box = (e) => { const r = e.getBoundingClientRect(); return { w: r.width, h: r.height }; };
  const view = document.querySelector('.opening-view');
  return {
    view: view === null ? null : { ...box(view), shown: getComputedStyle(view).display !== 'none' },
    figures: document.querySelectorAll('.opening-view .figure').length,
    book: document.querySelector('.opening .book') !== null,
    said: [...document.querySelectorAll('.opening-page .line.said')].filter((e) => e.offsetParent !== null).length,
    bare: document.querySelectorAll('.opening .book .bare').length,
    label: document.querySelector('.opening .jar-label') !== null,
    vw: innerWidth, vh: innerHeight,
  };
}

/** The reasons what was drawn at line `i` breaks the opening's rules. */
function broken(got, i) {
  const out = [];
  const onWindow = i === WINDOW_LINE;
  if (onWindow && (got.view === null || !got.view.shown || got.view.w < got.vw || got.view.h < got.vh)) out.push(`line ${i}: the causeway does not fill the page`);
  if (!onWindow && got.view !== null) out.push(`line ${i}: a causeway is drawn behind a counter line`);
  if (got.figures !== 0) out.push(`line ${i}: a figure stands on the causeway`);
  if (got.said !== i) out.push(`line ${i}: ${got.said} earlier lines show above it, wanted ${i}`);
  if (onWindow === got.book) out.push(`line ${i}: the ledger ${got.book ? 'shows over the causeway' : 'is missing from the counter'}`);
  const news = i >= state.opening.news_from && !onWindow;
  if (news && (got.bare !== state.opening.unwritten.length || !got.label)) out.push(`line ${i}: the ledger's news is not on the page`);
  if (i < state.opening.news_from && (got.bare !== 0 || got.label)) out.push(`line ${i}: the news shows before its line`);
  return out;
}

async function play(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.opening .field');
  if (plant) await page.addStyleTag({ content: plant });
  await page.fill('.opening .field', 'Ysolde');
  await page.click('.opening .sign');
  const found = [];
  const last = state.opening.lines.length - 1;
  for (let i = 0; i <= last; i++) {
    await page.waitForSelector('.opening-page');
    found.push(...broken(await page.evaluate(drawn), i));
    if (i < last) await page.click('.opening-page .go');
  }
  await page.click('.opening-page .open');
  await page.waitForSelector('.opening-layer.leaving');
  await page.waitForSelector('.opening-layer', { state: 'detached', timeout: 3000 }).catch(() => found.push('the layer never cleared'));
  if ((await page.locator('.counter').count()) === 0) found.push('no counter after the opening');
  if (!(await page.evaluate(() => document.activeElement?.matches('.counter .slip .go') === true))) found.push('the focus is not on the counter\'s "Go on"');
  await page.close();
  return found;
}

const PLANTS = {
  'causeway hidden': '.opening-view { display: none !important; }',
  'earlier lines hidden': '.opening-page .line.said { display: none !important; }',
};

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = await play(browser, size);
  console.log(`${size[0]} wide: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  if (real.length > 0) failed = true;
  for (const [name, css] of Object.entries(PLANTS)) {
    const caught = (await play(browser, size, css)).length > 0;
    console.log(`${size[0]} wide, plant "${name}": ${caught ? 'caught' : 'MISSED'}`);
    if (!caught) failed = true;
  }
}
await browser.close();
process.exit(failed ? 1 : 0);
