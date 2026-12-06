// A real-browser check that on a ring's own screen (a renewal, a one-tap releasing) no caption plate is overdrawn by the
// cord or a stretch (docs/decisions/presentation.md, "Captions draw above the cord"): at each phone width, the topmost thing
// at points across every caption's box is the caption, with the ring's drawings made hit-testable, and the plate is
// opaque, so nothing drawn beneath it shows through. By element boxes and computed style, never by looking at a picture.
// The page is the built bundle with its API stubbed from captured fixtures and a one-pixel stand-in for every art file.
// A planted cord stacked above the captions must be caught. Usage: npm run build && node render/ring/captions.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ROUTES, SCREENS } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

const WIDTHS = [360, 390];
const SHEETS = [['back room, a slack ring', 'renew'], ['back room, a one-tap releasing', 'unthread_now']];
const CORD = JSON.parse(readFileSync('test/unthreading/fixtures/first.json', 'utf8'));
const PIXEL = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAwS2OUAAAAABJRU5ErkJggg==', 'base64');

/** Runs in the page: for each caption on the ring's screen, what is drawn above it and how clear its plate is. */
function measure() {
  const style = document.createElement('style');
  style.textContent = '.ring-sheet * { pointer-events: auto !important; }';
  document.head.append(style);
  return [...document.querySelectorAll('.ring-sheet .th-ring .cap')].map((cap) => {
    const box = cap.getBoundingClientRect();
    const over = new Set();
    for (const fx of [.1, .3, .5, .7, .9]) for (const fy of [.2, .5, .8]) {
      const top = document.elementFromPoint(box.left + box.width * fx, box.top + box.height * fy);
      if (top !== null && (top.matches('.cord-art') || top.closest('.ring-face') !== null)) over.add(top.className || top.tagName);
    }
    return { name: cap.textContent, over: [...over], alpha: Number((getComputedStyle(cap).backgroundColor.match(/[\d.]+/g) ?? [])[3] ?? 1) };
  });
}

/** The reasons a measured screen breaks the rule, empty when it keeps it. */
export function problems(caps) {
  if (caps.length === 0) return ['the ring drew no captions'];
  return caps.flatMap((c) => [
    ...(c.over.length > 0 ? [`"${c.name}" has ${c.over.join(', ')} drawn over it`] : []),
    ...(c.alpha < 1 ? [`"${c.name}" has a plate that lets the cord show through (alpha ${c.alpha})`] : []),
  ]);
}

async function drawn(browser, width, [name, action], plant) {
  const page = await browser.newPage({ viewport: { width, height: 844 } });
  const screen = SCREENS.find((s) => s.name === name);
  await stub(page, screen);
  await page.route('**/*', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.startsWith('/assets/')) return route.fulfill({ contentType: 'image/png', body: PIXEL });
    if (/^\/api\/saves\/\d+\/rings\/[^/]+\/cord$/.test(path)) return route.fulfill({ json: CORD });
    return route.fallback();
  });
  await reach(page, screen);
  await page.click(`[data-action="${action}"]`);
  await page.waitForSelector('.ring-sheet .th-ring .cap');
  if (plant !== undefined) await page.addStyleTag({ content: plant });
  const found = problems(await page.evaluate(measure));
  await page.close();
  return found;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
for (const width of WIDTHS) {
  for (const sheet of SHEETS) {
    const found = await drawn(browser, width, sheet);
    lines.push(`${width} ${sheet[1]}: ${found.length === 0 ? 'ok' : found.join('; ')}`);
    ok &&= found.length === 0;
  }
}
const caught = await drawn(browser, 390, SHEETS[1], '.ring-sheet .th-ring .cord-art { position: relative; z-index: 2; }');
lines.push(`390, plant "the cord stacked above the captions": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
ok &&= caught.length > 0;
await browser.close();
console.log(lines.join('\n'));
process.exit(ok ? 0 : 1);
