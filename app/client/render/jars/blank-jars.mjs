// A real-browser check that Ebba's jars (one per memory spent, up to every recipe, the most a save can hold) sit in the counter's row, cover no
// button, keep each tier's order and never hide one tier's jar behind the other's, sit beside Shelves on the buttons' line, leave the counter's buttons in their one row and push nothing above the room line, on a phone and a wide screen.
// Measures the jar row against every visible button's box; a planted overlap, wrap or rise must go red. The page is
// the built bundle with its API stubbed from a captured fixture and no art (a missing sprite keeps its box).
// Every count from one to the most is measured at every size; the planted cases run at one and five.
// Usage: npm run build && node render/jars/blank-jars.mjs. Browser: playwright-core's own, or the binary named by CHROME.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const SIZES = [[390, 844], [1280, 800], [1920, 1080]]; // the last draws its icons a step larger, so its tools are taller than 44px
const MOST = JSON.parse(readFileSync('../gotobeds_app/content/data/recipes.json', 'utf8')).length; // a memory blanks a made recipe, once each (State.forgotten), and the last ending's scene blanks them all
const NEAR = 48; // CSS px: the counter top's own gap between things is 9 at 1280 beside the ledger (30 across the old full width)
const state = JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8'));
state.you = { ...state.you, name: 'Ysolde', gender: 'she' }; // a named save skips the opening and goes straight to the counter
state.opening = null;
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };
const JSON_BODIES = { '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/me': { account: true } };

async function stub(page, withState) {
  await page.route('**/*', (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    if (pathname === '/api/saves/1/state') return route.fulfill({ json: withState });
    if (pathname in JSON_BODIES) return route.fulfill({ json: JSON_BODIES[pathname] });
    return route.fulfill({ status: 404, body: '' });
  });
}

/** The jars' boxes, the counter top's box, and the visible buttons' boxes the page drew. */
function measure() {
  const box = (e) => { const r = e.getBoundingClientRect(); return { left: r.left, top: r.top, right: r.right, bottom: r.bottom }; };
  const shown = (e) => e.offsetParent !== null && e.getClientRects().length > 0;
  return { tools: [...document.querySelectorAll('.surface > .obj')].map((b) => ({ name: b.textContent.trim(), ...box(b) })),
    risen: [...document.querySelectorAll('.surface > *')].filter((e) => e.getClientRects().length > 0).map((e) => ({ name: e.className.split(' ')[0], ...box(e) })),
    jars: [...document.querySelectorAll('.blanks .ebba-jar')].map(box), surface: box(document.querySelector('.surface')),
    buttons: [...document.querySelectorAll('button:not(.ebba-jar)')].filter(shown).map((b) => ({ name: b.textContent.trim() || b.dataset.action || 'button', ...box(b) })) };
}

/** The reasons the drawn jars break the ruling, empty when they keep it. `bare` is the same page with the jar row hidden:
 * the jars may not move anything else on the counter top. */
function violations(m, bare, spent) {
  const out = [];
  if (m.jars.length !== spent) out.push(`drew ${m.jars.length} jars for ${spent} memories spent`);
  if (m.buttons.length === 0) out.push('measured no buttons');
  const tops = new Set(m.tools.map((t) => Math.round(t.top)));
  if (m.tools.length < 3 || tops.size > 1) out.push(`the counter's buttons are on ${tops.size} rows (${m.tools.length} measured)`);
  const others = (list) => list.filter((e) => e.name !== 'blanks');
  others(m.risen).forEach((e, i) => { if (Math.abs(e.top - others(bare.risen)[i].top) > 0.5) out.push(`the jars move ${e.name}`); });
  for (const e of m.risen) if (e.top < m.surface.top - 0.5) out.push(`${e.name} rides above the room line`);
  const shelves = m.tools.find((t) => t.name.startsWith('Shelves'));
  if (shelves === undefined || m.jars.length === 0) out.push('measured no Shelves button or no jars');
  else {
    const right = Math.max(...m.jars.map((j) => j.right));
    const middle = (Math.min(...m.jars.map((j) => j.top)) + Math.max(...m.jars.map((j) => j.bottom))) / 2;
    if (shelves.left - right < 0 || shelves.left - right > NEAR) out.push(`the jars are ${Math.round(shelves.left - right)}px from Shelves, not within ${NEAR}`);
    if (Math.abs(middle - (shelves.top + shelves.bottom) / 2) > 2) out.push('the jars are not on the line of the buttons');
  }
  const tiered = new Set(m.jars.map((j) => Math.round(j.top))).size > 1;
  const columns = new Set(m.jars.map((j) => Math.round(j.left))).size;
  if (tiered && columns !== Math.ceil(m.jars.length / 2)) out.push(`${m.jars.length} jars take ${columns} columns, not ${Math.ceil(m.jars.length / 2)}`);
  m.jars.forEach((j, i) => {
    if (tiered && i > 1 && j.left - m.jars[i - 2].left < 0.5) out.push(`jar ${i + 1} sits no further along than jar ${i - 1}`);
  });
  m.jars.forEach((j, i) => {
    if (j.left < m.surface.left || j.right > m.surface.right || j.top < m.surface.top || j.bottom > m.surface.bottom) out.push(`jar ${i + 1} leaves the counter top`);
    m.jars.slice(i + 1).forEach((k, d) => {
      if (j.top !== k.top && j.left < k.right && k.left < j.right && j.top < k.bottom && k.top < j.bottom) out.push(`jar ${i + 1} and jar ${i + d + 2} hide each other across the tiers`);
    });
    for (const b of m.buttons) {
      if (j.left < b.right && b.left < j.right && j.top < b.bottom && b.top < j.bottom) out.push(`jar ${i + 1} overlaps the "${b.name}" button`);
    }
  });
  return out;
}

async function counterAt(browser, [width, height], spent, plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, { ...state, costs: { ...state.costs, memories_spent: spent } });
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.blanks .ebba-jar');
  if (plant) { await page.addStyleTag({ content: plant }); await page.waitForTimeout(50); }
  const got = await page.evaluate(measure);
  await page.addStyleTag({ content: '.blanks { display: none !important; }' });
  const bare = await page.evaluate(measure);
  await page.close();
  return [got, bare];
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const plants = {
  'jars over a button': '.blanks { position: fixed !important; left: 0 !important; bottom: 0 !important; top: auto !important; }',
  'Mortar wrapped onto a second row': '.surface { flex-wrap: wrap !important; } .surface > .obj + .obj + .obj { flex: 0 0 100% !important; grid-row: 3 !important; }',
  'a stray jar row away from the buttons': '.blanks { order: -1 !important; margin-right: 200px !important; }',
  'counter riding above the room line': '.stock { height: 800px !important; max-height: none !important; align-self: end !important; } [data-layout="tall"] .counter { height: 100% !important; grid-template-rows: minmax(min-content, auto) minmax(14em, 42%) calc(var(--u) * 23px) !important; }',
};
const only = (...names) => Object.fromEntries(names.map((n) => [n, plants[n]]));

/** One size's lines, every count in turn; the sizes run side by side. */
async function sweep(size) {
  const lines = [];
  for (let n = 1; n <= MOST; n++) {
    const planted = { 1: only('a stray jar row away from the buttons'), 5: plants }[n] ?? {};
    const s = n === 1 ? '' : 's';
    const real = violations(...(await counterAt(browser, size, n)), n);
    lines.push([real.length === 0, `${size[0]} wide, ${n} jar${s} beside Shelves and clear of every button: ${real.length === 0 ? 'ok' : real.join('; ')}`]);
    for (const [name, css] of Object.entries(planted)) {
      const caught = violations(...(await counterAt(browser, size, n, css)), n);
      lines.push([caught.length > 0, `${size[0]} wide, ${n} jar${s}, plant "${name}": ${caught.length > 0 ? 'caught' : 'MISSED'}`]);
    }
  }
  return lines;
}
const results = (await Promise.all(SIZES.map(sweep))).flat();
results.forEach(([, line]) => console.log(line));
await browser.close();
process.exit(results.every(([good]) => good) ? 0 : 1);
