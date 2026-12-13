// A real-browser check that on the bottle's surface, with its Rules open, a tap anywhere on an item's tile reaches the tile and
// not the rules text beside or below it (#983). The calling is unguided, so the Rules box shows at once; each tile is probed at
// its centre and a few CSS px in from each corner, at the two widths the owner asked for. The page is the built bundle with its
// API stubbed from the captured calling and no art. Usage: npm run build && node render/hit/bottle-rules.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { chromium } from 'playwright-core';
import { ROUTES, SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const SCREEN = SCREENS.find((s) => s.name === 'bottle');
const SIZES = [[260, 563], [1280, 900]];
const INSET = 4;
// The rules text laid over the tray: the Rules box spread over the page.
const PLANT = '.rules { position: fixed; inset: 0; z-index: 9; background: #000; }';

/** In the page: each tile's name when a probed point of it lands on something other than the tile. */
function stolen() {
  const out = [];
  for (const tile of document.querySelectorAll('.bt-tray .pick')) {
    tile.scrollIntoView({ block: 'center', inline: 'center' });
    const r = tile.getBoundingClientRect();
    const points = [[r.left + r.width / 2, r.top + r.height / 2], [r.left + 4, r.top + 4], [r.right - 4, r.top + 4], [r.left + 4, r.bottom - 4], [r.right - 4, r.bottom - 4]];
    for (const [x, y] of points) {
      const hit = document.elementFromPoint(x, y);
      if (hit === null || !tile.contains(hit)) { out.push(`${tile.textContent.trim().slice(0, 20)} -> ${hit?.className || hit?.tagName}`); break; }
    }
  }
  return out;
}

async function probe(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, SCREEN);
  await page.route('**/api/callings/**', (route) => route.fulfill({ json: { ...ROUTES['/api/callings/'], guide: [] } }));
  await reach(page, SCREEN);
  await page.waitForSelector('details.rules');
  await page.click('details.rules summary');
  if (plant) await page.addStyleTag({ content: plant });
  await settle(page);
  const got = { tiles: await page.locator('.bt-tray .pick').count(), stolen: await page.evaluate(stolen) };
  await page.close();
  return got;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const got = await probe(browser, size);
  const bad = got.tiles === 0 ? ['no tiles found'] : got.stolen;
  console.log(`${size.join('x')}: ${got.tiles} tiles, ${bad.length === 0 ? 'every probed point reaches its tile' : bad.join('; ')}`);
  if (bad.length > 0) failed = true;
}
const planted = await probe(browser, SIZES[1], PLANT);
console.log(`plant "rules text over the tiles": ${planted.stolen.length > 0 ? 'caught' : 'MISSED'}`);
if (planted.stolen.length === 0) failed = true;
await browser.close();
process.exit(failed ? 1 : 0);
