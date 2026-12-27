// A real-browser sweep of every screen render/screens.mjs reaches, on a phone and a desk screen: no button exists twice with one copy out of
// sight, and every button's accessible name carries its visible text (#995). A hidden copy is the same action, fill and name
// as another button with one of them not shown; text a control keeps from the screen reader (a glyph) is not visible text, and
// stops and separators are ignored when the name is read against it. Settings is swept too: each of its sliders has a name
// and says its value in words. The page is the built bundle with its API stubbed from
// captured fixtures and no art. Usage: npm run build && node render/buttons/sweep.mjs
// Browser: playwright-core's own (`npx playwright-core install chromium`), or the binary named by CHROME.
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';
import { FRONT, frontStub } from '../fit/fit-front.mjs';

const SIZES = { phone: { width: 390, height: 844 }, desk: { width: 1440, height: 900 } };
const AT_ONCE = 12;
// The two defects planted into a drawn screen, each of which the sweep must report.
const PLANTS = {
  'a hidden copy of a button': () => {
    const copy = document.querySelector('button[data-action]').cloneNode(true);
    copy.style.display = 'none';
    document.body.append(copy);
  },
  'a name without the visible text': () => {
    const b = document.querySelector('button[data-action]');
    b.setAttribute('aria-label', 'Something else');
  },
};
const SETTINGS = FRONT.find((s) => s.name === 'Settings');
const UNSAID = () => document.querySelector('input[type="range"]').removeAttribute('aria-valuetext');

/** Runs in the page: the reasons a button is hidden twice over or named without its text. */
function sweep() {
  const norm = (t) => t.toLowerCase().replace(/[.,:;·]/g, ' ').replace(/\s+/g, ' ').trim();
  const shown = (e) => e.checkVisibility({ visibilityProperty: true });
  const seen = (e) => {
    const parts = [];
    const walk = (n) => {
      if (n.nodeType === Node.TEXT_NODE) parts.push(n.textContent);
      else if (n.nodeType === Node.ELEMENT_NODE && n.getAttribute('aria-hidden') !== 'true') {
        const block = getComputedStyle(n).display !== 'inline';
        if (block) parts.push(' ');
        n.childNodes.forEach(walk);
        if (block) parts.push(' ');
      }
    };
    e.childNodes.forEach(walk);
    return norm(parts.join(''));
  };
  const describe = (e) => `${e.dataset.action ?? e.className} "${seen(e).slice(0, 36)}"`;
  const out = [];
  const groups = new Map();
  for (const b of document.querySelectorAll('button, [role="button"]')) {
    const name = b.getAttribute('aria-label') ?? b.textContent;
    const key = `${b.dataset.action ?? ''}|${b.dataset.fill ?? ''}|${norm(name)}`;
    groups.set(key, [...(groups.get(key) ?? []), b]);
    const label = b.getAttribute('aria-label');
    if (label !== null && shown(b) && seen(b) !== '' && !norm(label).includes(seen(b))) out.push(`name lacks its text: ${describe(b)}, named "${label.slice(0, 50)}"`);
  }
  for (const s of document.querySelectorAll('input[type="range"]')) {
    if (!s.getAttribute('aria-label') || !s.getAttribute('aria-valuetext')) out.push(`a slider without a name or a spoken value: ${s.className}`);
  }
  if (groups.size === 0) out.push('no buttons drawn');
  for (const group of groups.values()) {
    if (group.length > 1 && group.some((b) => !shown(b))) out.push(`${group.length - group.filter(shown).length} hidden of ${group.length} copies: ${describe(group[0])}`);
  }
  return out;
}

async function swept(browser, screen, size, plant) {
  const page = await browser.newPage({ viewport: size });
  if (screen.front === undefined) { await stub(page, screen); await reach(page, screen); } else { await frontStub(page); await screen.front(page); }
  if (plant !== undefined) await page.evaluate(plant);
  const found = await page.evaluate(sweep);
  await page.close();
  return found;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
const problems = [];
const started = Date.now();
const runs = Object.entries(SIZES).flatMap(([size, viewport]) => [...SCREENS, SETTINGS].map((screen) => ({ size, viewport, screen })));
for (let i = 0; i < runs.length; i += AT_ONCE) {
  const batch = runs.slice(i, i + AT_ONCE);
  const results = await Promise.all(batch.map((r) => swept(browser, r.screen, r.viewport)));
  batch.forEach((r, j) => results[j].forEach((p) => problems.push(`${r.screen.name} (${r.size}): ${p}`)));
}
console.log(`${SCREENS.length + 1} screens swept at ${Object.keys(SIZES).length} sizes: ${problems.length === 0 ? 'no hidden copies, every name holds its text' : `${problems.length} problems`}`);
for (const p of problems) console.log(`  ${p}`);
if (problems.length > 0) failed = true;
for (const [name, plant, on] of [...Object.entries(PLANTS).map((p) => [...p, SCREENS[0]]), ['a slider with no spoken value', UNSAID, SETTINGS]]) {
  const caught = (await swept(browser, on, SIZES.phone, plant)).length > 0;
  console.log(`plant "${name}": ${caught ? 'caught' : 'MISSED'}`);
  if (!caught) failed = true;
}
await browser.close();
console.log(`${runs.length} sweeps in ${((Date.now() - started) / 1000).toFixed(1)} s`);
process.exit(failed ? 1 : 0);
