// A real-browser check that the front page's motion comes to rest (docs/decisions/presentation.md, "One start press,
// and motion that comes to rest"): every animation on the lane ends within REST_MS of the page loading, a redraw
// carries each on rather than restarting it, "Open the shop" is fully clear from the first frame, and with motion off
// nothing animates and the name shows clear at once. API and art are stubbed, as in phone-counter.mjs. Usage: npm run
// build && node render/front-motion.mjs
import { chromium } from 'playwright-core';

const REST_MS = 15000;
const JSON_BODIES = { '/api/saves': { saves: [], max_saves: 3 }, '/api/me': { account: false } };

async function open(browser, reducedMotion) {
  const page = await browser.newPage({ viewport: { width: 1366, height: 768 }, reducedMotion });
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname in JSON_BODIES) return route.fulfill({ json: JSON_BODIES[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('http://front.test/');
  await page.getByRole('button', { name: 'Open the shop' }).waitFor();
  return page;
}

/** Each lane animation's name, its end time on the document timeline (ms from the page loading) and its progress. A redraw part-way
 *  cancels the animations of the nodes it replaces, so only those still on the page count. */
const laneAnimations = (page) => page.evaluate(async () => {
  const lane = () => document.getAnimations().filter((a) => a.effect?.target?.closest?.('.lane') && a.effect.target.isConnected);
  await Promise.allSettled(lane().map((a) => a.ready));
  return lane().map((a) => ({ name: a.animationName, end: a.startTime + a.effect.getComputedTiming().endTime, progress: a.effect.getComputedTiming().progress }));
});

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const failures = [];
const page = await open(browser, 'no-preference');
const first = await laneAnimations(page);
if (first.length === 0) failures.push('no lane animations found: the check would pass on anything');
for (const a of first) if (!(a.end <= REST_MS)) failures.push(`${a.name} ends at ${a.end} ms, after ${REST_MS}`);
const plate = await page.getByRole('button', { name: 'Open the shop' }).evaluate((b) => {
  let o = 1;
  for (let n = b; n !== null; n = n.parentElement) o *= Number(getComputedStyle(n).opacity);
  return o;
});
if (plate !== 1) failures.push(`"Open the shop" opacity ${plate} on the first frame`);
const name = (list) => list.find((a) => a.name === 'lane-name-clear')?.progress;
await page.waitForTimeout(1500);
const before = name(await laneAnimations(page));
await page.setViewportSize({ width: 1300, height: 760 });
await page.waitForTimeout(300);
const after = name(await laneAnimations(page));
if (!(before > 0.2) || !(after > before)) failures.push(`a redraw restarted the name's fade (progress ${before} then ${after})`);
await page.close();

const still = await open(browser, 'reduce');
const moving = await laneAnimations(still);
if (moving.length > 0) failures.push(`motion off still animates: ${moving.map((a) => a.name).join(', ')}`);
const nameOpacity = await still.locator('.lane-name').evaluate((n) => getComputedStyle(n).opacity);
if (nameOpacity !== '1') failures.push(`motion off: the name's opacity is ${nameOpacity}`);

await browser.close();
console.log(failures.length === 0 ? `ok front-motion animations=${first.length}` : failures.join('\n'));
process.exit(failures.length === 0 ? 0 : 1);
