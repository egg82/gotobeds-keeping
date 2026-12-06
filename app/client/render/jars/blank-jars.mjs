// A real-browser check that Ebba's jars (one per memory spent) sit in the counter's row and cover no button, on a phone
// and a wide screen. Measures the jar row against every visible button's box; a planted overlap must go red. The page is
// the built bundle with its API stubbed from a captured fixture and no art (a missing sprite keeps its box).
// Usage: npm run build && node render/jars/blank-jars.mjs. Browser: playwright-core's own, or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const SIZES = [[390, 844], [1280, 800]];
const SPENT = 3;
const state = JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8'));
state.you = { ...state.you, name: 'Ysolde', gender: 'she' }; // a named save skips the opening and goes straight to the counter
state.opening = null;
state.costs = { ...state.costs, memories_spent: SPENT };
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

/** The jars' boxes, the counter top's box, and the visible buttons' boxes the page drew. */
function measure() {
  const box = (e) => { const r = e.getBoundingClientRect(); return { left: r.left, top: r.top, right: r.right, bottom: r.bottom }; };
  const shown = (e) => e.offsetParent !== null && e.getClientRects().length > 0;
  return { jars: [...document.querySelectorAll('.blanks .ebba-jar')].map(box), surface: box(document.querySelector('.surface')),
    buttons: [...document.querySelectorAll('button')].filter(shown).map((b) => ({ name: b.textContent.trim() || b.dataset.action || 'button', ...box(b) })) };
}

/** The reasons the drawn jars break the ruling, empty when they keep it. */
function violations(m) {
  const out = [];
  if (m.jars.length !== SPENT) out.push(`drew ${m.jars.length} jars for ${SPENT} memories spent`);
  if (m.buttons.length === 0) out.push('measured no buttons');
  m.jars.forEach((j, i) => {
    if (j.left < m.surface.left || j.right > m.surface.right || j.top < m.surface.top || j.bottom > m.surface.bottom) out.push(`jar ${i + 1} leaves the counter top`);
    for (const b of m.buttons) {
      if (j.left < b.right && b.left < j.right && j.top < b.bottom && b.top < j.bottom) out.push(`jar ${i + 1} overlaps the "${b.name}" button`);
    }
  });
  return out;
}

async function counterAt(browser, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.blanks .ebba-jar');
  if (plant) { await page.addStyleTag({ content: plant }); await page.waitForTimeout(50); }
  const got = await page.evaluate(measure);
  await page.close();
  return got;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
for (const size of SIZES) {
  const real = violations(await counterAt(browser, size));
  console.log(`${size[0]} wide, jars clear of every button: ${real.length === 0 ? 'ok' : real.join('; ')}`);
  // The old row, put back: absolutely placed over the room line, and a jar dropped onto the bottom bar's first button.
  const plant = '.blanks { position: fixed !important; left: 0 !important; bottom: 0 !important; top: auto !important; }';
  const caught = violations(await counterAt(browser, size, plant));
  console.log(`${size[0]} wide, plant "jars over a button": ${caught.length > 0 ? 'caught' : 'MISSED'}`);
  if (real.length > 0 || caught.length === 0) failed = true;
}
await browser.close();
process.exit(failed ? 1 : 0);
