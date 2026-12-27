// A real-browser check that the font starts plain on a phone, held either way, and pixel on a desk, and that a font the
// player chose is kept on both. The control asks a phone for the desk's answer, which must fail.
// Usage: npm run build && node render/opening/font.mjs
import { chromium } from 'playwright-core';

const PAGE = '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>';
const phone = (width, height) => ({ viewport: { width, height }, isMobile: true, hasTouch: true });
const CASES = [
  ['phone upright', phone(448, 860), null, 'plain'],
  ['phone on its side', phone(900, 400), null, 'plain'],
  ['desk', { viewport: { width: 1280, height: 800 } }, null, 'pixel'],
  ['phone, pixel chosen', phone(448, 860), 'pixel', 'pixel'],
  ['desk, plain chosen', { viewport: { width: 1280, height: 800 } }, 'plain', 'plain'],
];

const browser = await chromium.launch({ executablePath: process.env.CHROME });
async function fontOn(device, chosen) {
  const ctx = await browser.newContext(device);
  if (chosen !== null) await ctx.addInitScript((font) => localStorage.setItem('gotobeds.prefs', JSON.stringify({ font })), chosen);
  const page = await ctx.newPage();
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: PAGE });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('http://gb.test/');
  await page.waitForFunction(() => document.documentElement.dataset.font !== undefined);
  const font = await page.evaluate(() => document.documentElement.dataset.font);
  await ctx.close();
  return font;
}

let failed = false;
for (const [name, device, chosen, want] of CASES) {
  const got = await fontOn(device, chosen);
  console.log(`${got === want ? 'ok' : 'FAIL'} ${name}: ${got}`);
  if (got !== want) failed = true;
}
const caught = (await fontOn(CASES[0][1], null)) !== CASES[2][3];
console.log(caught ? 'ok control: a phone does not give the desk\'s answer' : 'FAIL the control was not caught');
await browser.close();
process.exit(failed || !caught ? 1 : 0);
