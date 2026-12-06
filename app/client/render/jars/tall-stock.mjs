// A real-browser check that a phone's counter holds the most stock the game can (10 kinds of ingredient and 6 remedies, on a
// day-150 walked save's state) with nothing above the room line, the stock clear of the customer's talk box, and the bottom
// bar inside the screen at the top of the page and at its foot, and (at 375 and 360 wide) the candle on the buttons' row. The page is
// the built bundle with its API stubbed; a planted overflow, a planted unpinned bar and a planted wrapped candle must each go
// red, each at its first catch.
// Usage: npm run build && node render/jars/tall-stock.mjs. Browser: playwright-core's own, or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const SIZES = [{ width: 390, height: 667 }, { width: 375, height: 667 }, { width: 360, height: 667 }];
const state = JSON.parse(readFileSync('test/counter/fixtures/walked_day150_full_stock.json', 'utf8'));
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const JSON_BODIES = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': state, '/api/me': { account: true } };

async function stub(page) {
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname in JSON_BODIES) return route.fulfill({ json: JSON_BODIES[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
}

/** What the page drew, as boxes: the counter top, its direct children, the stock, the talk box and its buttons, the bar. */
function measure() {
  const box = (e) => { const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, left: r.left, right: r.right }; };
  const layer = document.querySelector('.counter-layer');
  return { height: innerHeight, scrolls: layer.scrollHeight > layer.clientHeight, surface: box(document.querySelector('.surface')),
    kids: [...document.querySelectorAll('.surface > *')].filter((e) => e.getClientRects().length > 0).map((e) => ({ name: e.className.split(' ')[0], ...box(e) })),
    candle: box(document.querySelector('.candle-slot')), buttons: box(document.querySelector('.surface > .obj')), stock: box(document.querySelector('.stock')), tiles: document.querySelectorAll('.stock .held').length,
    talk: [document.querySelector('.talk'), ...document.querySelectorAll('.talk button')].map(box), bar: box(document.querySelector('.counter > .shelf')) };
}

/** The first way `m` breaks the ruling, or null; `at` names the scroll position. */
function broken(m, at) {
  if (m.tiles !== 16) return `drew ${m.tiles} tiles, not the 16 of the fullest stock`;
  const kid = m.kids.find((k) => k.top < m.surface.top - 0.5);
  if (kid !== undefined) return `${at}: ${kid.name} sits above the room line`;
  if (m.candle.top >= m.buttons.bottom) return `${at}: the candle wrapped under the buttons' row`;
  const talk = m.talk.find((t) => t.left < m.stock.right && m.stock.left < t.right && t.top < m.stock.bottom && m.stock.top < t.bottom);
  if (talk !== undefined) return `${at}: the stock overlaps the talk box`;
  if (m.bar.top < 0 || m.bar.bottom > m.height + 0.5) return `${at}: the bottom bar is off the screen`;
  return null;
}

async function firstBreak(browser, size, plant) {
  const page = await browser.newPage({ viewport: size });
  await stub(page);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.stock .held');
  if (plant) { await page.addStyleTag({ content: plant }); await page.waitForTimeout(50); }
  const top = await page.evaluate(measure);
  let found = broken(top, 'at the top');
  if (found === null) {
    await page.evaluate(() => { const l = document.querySelector('.counter-layer'); l.scrollTop = l.scrollHeight; });
    await page.waitForTimeout(50);
    found = broken(await page.evaluate(measure), 'at the foot');
    if (found === null && !top.scrolls) found = 'the page does not scroll, so the fullest stock was not measured past the screen';
  }
  await page.close();
  return found;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = await firstBreak(browser, size, null);
  console.log(`${size.width} wide, ${size.height} high, the fullest stock: ${real ?? 'ok'}`);
  if (real !== null) failed = true;
}
const plants = [
  [SIZES[0], 'the counter top fixed at its old height, the stock overflowing upward', '.counter { height: 100% !important; grid-template-rows: minmax(min-content, auto) minmax(14em, 42%) calc(var(--u) * 23px) !important; }'],
  [SIZES[0], 'the bottom bar left in the page', '.counter > .shelf { position: static !important; }'],
  [SIZES[1], 'the candle wrapped under the buttons', '.surface { --gap: 2.4% !important; }'],
  [SIZES[2], 'the candle wrapped under the buttons', '.surface > .obj { padding-inline: .7em !important; }'],
];
for (const [size, name, css] of plants) {
  const caught = await firstBreak(browser, size, css);
  console.log(`${size.width} wide, plant "${name}": ${caught === null ? 'MISSED' : `caught (${caught})`}`);
  if (caught === null) failed = true;
}
await browser.close();
process.exit(failed ? 1 : 0);
