// A real-browser check of a scene line's picture at the counter: the pane fills the room (the wall and the counter top,
// beside the ledger on a wide screen and behind it on a phone), and the talk stays on top and can be pressed; it draws what the line's fields name (the figures at their posts on the window, the step's
// figures on its sill, the shop's front, a light over the counter, the lamp on the sill), every figure whole inside it,
// and nothing for a line with no
// backdrop; and going on to a line with another picture redraws it. The page is the built bundle with its API stubbed in
// the browser, from the captured day-7 walk with the first line's picture fields set per case, so it needs no server and
// no bought art. Each rule is also run against the page with it broken, which the check must catch.
// Usage: npm run build && node render/scenes.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const SIZES = [[390, 844], [1440, 900]];
const walk = JSON.parse(readFileSync('test/counter/fixtures/walk_scene.json', 'utf8'));
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 9, summary: null };

/** Each case: the picture fields set on the walk's first line, and what the pane must hold for them. */
const CASES = [
  { name: 'window', picture: {}, want: { pane: 'window', figures: 1, step: 0, lane: false, lamp: false } },
  { name: 'step', picture: { backdrop: 'step', figures: [0, 0], light: 'dusk' }, want: { pane: 'step', figures: 2, step: 2, lane: false, lamp: false } },
  { name: 'front', picture: { backdrop: 'front', figures: [], light: 'dawn' }, want: { pane: 'front', figures: 0, step: 0, lane: true, lamp: false } },
  { name: 'counter light', picture: { backdrop: 'counter', figures: [], light: 'four_am' }, want: { pane: 'counter', figures: 0, step: 0, lane: false, lamp: false } },
  { name: 'lamp', picture: { backdrop: 'window', figures: [], light: 'lamp' }, want: { pane: 'window', figures: 0, step: 0, lane: false, lamp: true } },
  { name: 'none', picture: { backdrop: null, figures: [], light: null }, want: { pane: null } },
];

function stateFor(picture) {
  const state = structuredClone(walk);
  Object.assign(state.counter.lines[0], picture);
  return state;
}

async function stub(page, state) {
  const bodies = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/saves/1/state': state, '/api/me': { account: true } };
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname in bodies) return route.fulfill({ json: bodies[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
}

/** What the room draws now. */
function drawn() {
  const pane = document.querySelector('.counter > .scene-pane:not(.none)');
  const [wall, ctop] = ['.band-top', '.surface'].map((s) => document.querySelector(`.counter > ${s}`).getBoundingClientRect());
  // On a phone the causeway and the step take the wall's place above the strip (#1016); every other picture covers the room.
  const aloft = document.querySelector('[data-layout="tall"]') !== null && ['window', 'step'].includes(pane?.dataset.backdrop);
  const room = aloft ? wall : { left: Math.min(wall.left, ctop.left), top: Math.min(wall.top, ctop.top), right: Math.max(wall.right, ctop.right), bottom: Math.max(wall.bottom, ctop.bottom) };
  const go = document.querySelector('.slip .go');
  const r = pane?.getBoundingClientRect();
  const g = go?.getBoundingClientRect();
  const top = g === undefined ? null : document.elementFromPoint(g.x + g.width / 2, g.y + g.height / 2);
  const shown = pane !== null && getComputedStyle(pane).display !== 'none';
  return {
    pane: shown ? pane.dataset.backdrop : null,
    covers: shown && ['left', 'top', 'right', 'bottom'].every((k) => Math.abs(r[k] - room[k]) < 2),
    figures: pane?.querySelectorAll('.figure').length ?? 0,
    step: [...(pane?.querySelectorAll('.figure.at-step') ?? [])].filter((e) => e.getBoundingClientRect().height > 0).length,
    sill: pane?.querySelector('.step-sill') !== null && pane !== null,
    lane: (pane?.querySelectorAll('.lane .lane-art').length ?? 0) > 0,
    lamp: pane?.querySelector('.scene-lamp') !== null && pane !== null,
    goOnTop: go !== null && top !== null && go.contains(top),
    inside: [...(pane?.querySelectorAll('.figure') ?? [])].every((f) => {
      const b = f.getBoundingClientRect();
      return b.left >= r.left - 1 && b.right <= r.right + 1;
    }),
  };
}

function broken(got, want, label) {
  const out = [];
  if (got.pane !== want.pane) out.push(`${label}: the pane is ${got.pane}, wanted ${want.pane}`);
  if (want.pane === null) return out;
  if (!got.covers) out.push(`${label}: the picture does not fill the room`);
  if (!got.goOnTop) out.push(`${label}: the talk is under the picture`);
  if (!got.inside) out.push(`${label}: a figure is cut off at the picture's edge`);
  if (got.figures !== want.figures) out.push(`${label}: ${got.figures} figures, wanted ${want.figures}`);
  if (got.step !== want.step) out.push(`${label}: ${got.step} figures on the step, wanted ${want.step}`);
  if (got.sill !== (want.pane === 'step')) out.push(`${label}: the step's sill is ${got.sill ? 'drawn' : 'missing'}`);
  if (got.lane !== want.lane) out.push(`${label}: the shop's front is ${got.lane ? 'drawn' : 'missing'}`);
  if (got.lamp !== want.lamp) out.push(`${label}: the lamp is ${got.lamp ? 'drawn' : 'missing'}`);
  return out;
}

async function play(browser, [width, height], plant) {
  const found = [];
  for (const c of CASES) {
    const page = await browser.newPage({ viewport: { width, height } });
    await stub(page, stateFor(c.picture));
    await page.goto('http://gb.test/');
    await page.click('[data-plate="door"]');
    await page.waitForSelector('.counter .slip .go');
    if (plant) await page.addStyleTag({ content: plant });
    await page.waitForTimeout(50);
    found.push(...broken(await page.evaluate(drawn), c.want, c.name));
    const pressed = await page.click('.slip .go', { timeout: 3000 }).then(() => true, () => false);
    if (!pressed) found.push(`${c.name}: Go on cannot be pressed`);
    else found.push(...broken(await page.evaluate(drawn), { pane: 'window', figures: 2, step: 0, lane: false, lamp: false }, `${c.name}, then the next line`));
    await page.close();
    // A plant needs catching once; the real run still checks every case.
    if (plant && found.length > 0) break;
  }
  return found;
}

const PLANTS = {
  'picture hidden': '.counter-view { display: none !important; }',
  'talk under the picture, spread over the ledger': '.counter > .scene-pane { grid-column: 1 / -1 !important; } .ledger-col { z-index: 1 !important; }',
  'step figures hidden': '.view .figure.at-step { display: none !important; }',
  'near figure off the edge': '.counter > .scene-pane .view .figure:not(.at-step) { left: -40px !important; }',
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
