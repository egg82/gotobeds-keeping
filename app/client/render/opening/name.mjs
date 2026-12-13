// A real-browser check that a name the server refuses shows a line naming what a name may hold, built from the words the
// refusal carried, in view on a phone and at desktop width; that editing the name takes the line (and the shake) away;
// and that the next, valid name signs without a reload. The page is the built bundle with its API stubbed in the browser.
// The rule is also run against a page with the line hidden, which the check must catch.
// Usage: npm run build && node render/opening/name.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const SIZES = [[390, 844], [1280, 800]];
const state = JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8'));
const named = JSON.parse(readFileSync('test/opening/fixtures/named_result.json', 'utf8'));
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const JSON_BODIES = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': state, '/api/me': { account: true } };
const ALLOWS = ['spaces', 'apostrophes', 'hyphens', 'full stops'];

async function stub(page, refusals) {
  let sent = 0;
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname.endsWith('/commands')) return sent++ < refusals ? route.fulfill({ status: 422, json: { error: 'bad_name', line: null, allows: ALLOWS } }) : route.fulfill({ json: named });
    if (pathname in JSON_BODIES) return route.fulfill({ json: JSON_BODIES[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
}

const shown = () => {
  const line = document.querySelector('.opening .name-refused');
  if (line === null || line.textContent.trim() === '') return null;
  const r = line.getBoundingClientRect();
  const visible = getComputedStyle(line).display !== 'none' && r.height > 0 && r.left >= 0 && r.right <= innerWidth;
  return { text: line.textContent, visible, shaking: document.querySelector('.opening .sign').classList.contains('refused') };
};

async function play(browser, [width, height], plant, shot) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, 1);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.opening .field');
  if (plant) await page.addStyleTag({ content: plant });
  const found = [];
  await page.fill('.opening .field', 'Ebba & Co');
  await page.click('.opening .sign');
  await page.waitForSelector('.opening .name-refused:not(:empty)', { state: 'attached', timeout: 3000 }).catch(() => {});
  const line = await page.evaluate(shown);
  if (shot) await page.screenshot({ path: `${shot}-refused.png` });
  if (line === null || !line.visible) found.push('a refused name shows no line in view');
  else if (!ALLOWS.every((w) => line.text.includes(w))) found.push(`the line leaves out what the server allowed: "${line.text}"`);
  if (found.length === 0) {
    await page.fill('.opening .field', 'Wren');
    const after = await page.evaluate(shown);
    if (after !== null || (await page.locator('.opening .sign.refused').count()) > 0) found.push('editing the name leaves the refusal on the page');
    if (shot) await page.screenshot({ path: `${shot}-edited.png` });
    await page.click('.opening .sign');
    await page.waitForSelector('.opening-page', { timeout: 3000 }).catch(() => found.push('a valid name does not sign after a refusal'));
  }
  await page.close();
  return found;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = await play(browser, size, null, process.env.SHOTS ? `${process.env.SHOTS}-${size[0]}` : null);
  console.log(`${size[0]} wide: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  if (real.length > 0) failed = true;
}
// A planted case at the phone size only: the line hidden by the page.
const planted = await play(browser, SIZES[0], '.name-refused { display: none !important; }');
console.log(`${SIZES[0][0]} wide, plant "line hidden": ${planted.length > 0 ? 'caught' : 'MISSED'}`);
if (planted.length === 0) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
