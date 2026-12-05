// A real-browser check of the back room's choices row (docs/decisions/principles.md, "One action, one word, one
// place"): at every desktop size and the phone, each choices card's box sits wholly above the table edge (the wall's
// bottom, where the band ends) and clear of the rings above it, the longest card the content makes (a one-tap release
// with several callers coming back in the afternoon beside Stay up's note). By element boxes, never text. The page is
// the built bundle with its API stubbed from a captured fixture, so it needs no server and no bought art. A planted row
// pinned to the top of the band must be caught. Usage: npm run build && node render/back-room-choices.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const SIZES = [[390, 844], [1024, 768], [1280, 720], [1440, 900]];
const state = JSON.parse(readFileSync('test/unthreading/fixtures/one_tap_night.json', 'utf8'));
const callers = ['Wat Fenner', 'Lettice Crane', 'Nan Teale', 'Abner Thew'].map((name, i) => ({ id: `c${i}`, name, portrait: null }));
state.release_work[0].later = callers;
state.stay_up.later = callers;
state.wall = ['Kit', 'Gran', 'Maud', 'The ferryman', 'The almswoman'].map((name, i) => ({ ...structuredClone(state.wall[0]), ring: `r${i}`, name: `${name}'s keeping` }));
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const bodies = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': state, '/api/me': { account: true } };

/** Runs in the page: the table edge, the choices cards and the rings, as boxes. */
function measure() {
  const box = (e) => { const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom }; };
  return {
    edge: box(document.querySelector('.counter.back .band-top')).bottom,
    cards: [...document.querySelectorAll('.counter.back .choices .choice')].map(box),
    rings: [...document.querySelectorAll('.counter.back .keep')].map(box),
  };
}

/** The reasons the measured row breaks the rule, empty when it keeps it. */
export function problems({ edge, cards, rings }) {
  if (cards.length < 2 || rings.length === 0) return ['the back room drew no choices or no rings'];
  return [
    ...cards.filter((c) => c.bottom > edge + 0.5).map((c) => `a card ends ${Math.round(c.bottom - edge)}px below the table edge`),
    ...cards.flatMap((c) => rings.filter((r) => r.bottom > c.top + 0.5 && r.top < c.bottom).map(() => 'a card overlaps a ring')),
  ];
}

async function drawn(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await page.route('**/*', (route) => {
    const pathname = new URL(route.request().url()).pathname.replace(/^\/api\/saves\/\d+\//, '/api/saves/1/');
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname in bodies) return route.fulfill({ json: bodies[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.click('[data-action="to_back_room"]');
  await page.waitForSelector('[data-action="unthread_now"]', { state: 'attached', timeout: 5000 }).catch(async (e) => { await page.screenshot({ path: process.env.SHOTS + "/fail.png" }); throw e; });
  if (plant !== undefined) await page.addStyleTag({ content: plant });
  if (process.env.SHOTS !== undefined) await page.screenshot({ path: `${process.env.SHOTS}/back-room-choices-${width}${plant === undefined ? '' : '-planted'}.png` });
  const got = await page.evaluate(measure);
  await page.close();
  return problems(got);
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
for (const size of SIZES) {
  const found = await drawn(browser, size);
  lines.push(`${size[0]}x${size[1]}: ${found.length === 0 ? 'ok' : found.join('; ')}`);
  ok &&= found.length === 0;
}
// The band grows into the table at a larger text size (#548), so the plant pins it back to its old share as well.
const PLANT = '.back .wall-col > .keepings { flex: 0 0 300px; } [data-layout="wide"] .counter.back { grid-template-rows: 62% 26% 12%; }';
const caught = await drawn(browser, [1280, 720], PLANT);
lines.push(`1280x720, plant "a wall that will not give up its height, in a band that will not grow": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
ok &&= caught.length > 0;
await browser.close();
console.log(lines.join('\n'));
process.exit(ok ? 0 : 1);
