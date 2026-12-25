// A real-browser check that the opening's Skip button sits clear of the counter's tool row and bar beneath it on a phone
// and at desktop width, on every line of the opening (the lines stack up the page, so Skip drops onto the tools later on). The page is the built bundle with its API stubbed in the browser.
// The rule is also run against a page with Skip pushed onto the tool row, which the check must catch. Pressing Skip
// leaves the focus on the counter's "Go on".
// Usage: npm run build && node render/opening/skip.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const SIZES = [[390, 844], [1280, 800]];
const state = JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8'));
state.opening.skippable = true;
const named = JSON.parse(readFileSync('test/opening/fixtures/named_result.json', 'utf8'));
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

/** The tool and bar buttons showing on the counter beneath the opening that Skip lands on, if any. */
function overlaps() {
  const skip = document.querySelector('.opening .skip').getBoundingClientRect();
  const hit = (r) => r.width > 0 && r.left < skip.right && r.right > skip.left && r.top < skip.bottom && r.bottom > skip.top;
  return [...document.querySelectorAll('.counter button, .counter [role="button"]')].filter((e) => getComputedStyle(e).visibility === 'visible' && hit(e.getBoundingClientRect())).map((e) => (e.textContent || e.className).trim().slice(0, 30));
}

async function play(browser, [width, height], plant, shot) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.opening .field');
  await page.fill('.opening .field', 'Ysolde');
  await page.click('.opening .sign');
  if (plant) await page.addStyleTag({ content: plant });
  const found = [];
  for (let i = 0; i < state.opening.lines.length && found.length === 0; i++) {
    await page.waitForSelector('.opening .skip');
    if (shot) await page.screenshot({ path: `${shot}-line${i}.png` });
    found.push(...(await page.evaluate(overlaps)).map((name) => `line ${i}: Skip sits over "${name}"`));
    if (i < state.opening.lines.length - 1) await page.click('.opening-page .go');
  }
  await page.close();
  return found;
}

const PLANT = '.counter-layer :is(.surface .tool, .shelf .obj) { visibility: visible !important; } .opening-foot { position: fixed !important; inset: auto auto 40px 20px !important; }';
const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = await play(browser, size, null, process.env.SHOTS ? `${process.env.SHOTS}-${size[0]}` : null);
  console.log(`${size[0]} wide: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  if (real.length > 0) failed = true;
}
// A planted case at the phone size only, stopped at its first catch: Skip pinned over the bar, the bar's buttons shown.
const planted = await play(browser, SIZES[0], PLANT);
console.log(`${SIZES[0][0]} wide, plant "skip over the tools": ${planted.length > 0 ? 'caught' : 'MISSED'}`);
if (planted.length === 0) failed = true;
const skipped = await browser.newPage();
await stub(skipped);
await skipped.goto('http://gb.test/');
await skipped.click('[data-plate="door"]');
await skipped.fill('.opening .field', 'Ysolde');
await skipped.click('.opening .sign');
await skipped.click('.opening .skip');
await skipped.waitForSelector('.opening-layer', { state: 'detached' });
const onGo = await skipped.evaluate(() => document.activeElement?.matches('.counter .slip .go') === true);
console.log(`skipped: the focus is ${onGo ? 'on "Go on"' : 'NOT on "Go on"'}`);
if (!onGo) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
