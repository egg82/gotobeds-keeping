// The action vocabulary's gate in a real browser (docs/decisions.md, "One action, one word, one place"): every screen in
// render/screens.mjs, at phone and desktop width, holds to src/actions/vocabulary.ts by `data-action` and region. The
// page is the built bundle with its API stubbed from captured fixtures and no art, so it needs neither a server nor
// the bought art. A screen marked `xfail` must fail with exactly its expected reason (strict: passing fails the run).
// Planted breakages prove the gate can fail. Usage: npm run build && node render/actions.mjs
// To look at the screens: SHOTS=<dir> saves a picture of each, ASSETS=<assets volume> draws them with the art.
import { build } from 'esbuild';
import { existsSync, mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { collect, violations } from './actions-check.mjs';
import { ROUTES, SCREENS, resultOf, startState } from './screens.mjs';

const SIZES = [[390, 844], [1440, 900]];
const bundled = await build({ entryPoints: ['src/actions/vocabulary.ts'], bundle: true, platform: 'node', format: 'esm', write: false, logLevel: 'warning' });
const { ACTIONS, labelOf } = await import(`data:text/javascript;base64,${Buffer.from(bundled.outputFiles[0].text).toString('base64')}`);
const SAVE = { save_id: 1, number: 1, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', commands: 0, summary: null };

async function stub(page, screen) {
  const json = { ...ROUTES, '/api/saves': { saves: [SAVE], max_saves: 3 }, '/api/me': { account: true }, '/api/saves/1/state': startState(screen) };
  const result = resultOf(screen);
  await page.route('**/*', (route) => {
    const pathname = new URL(route.request().url()).pathname.replace(/^\/api\/saves\/\d+\//, '/api/saves/1/');
    if (pathname === '/') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/build/game.css"><div id="game"></div><script type="module" src="/build/game.js"></script>' });
    if (pathname.startsWith('/build/')) return route.fulfill({ path: pathname.slice(1) });
    const art = process.env.ASSETS === undefined ? null : `${process.env.ASSETS}${pathname.slice('/assets'.length)}`;
    if (art !== null && pathname.startsWith('/assets/') && existsSync(art)) return route.fulfill({ path: art });
    if (pathname === '/api/saves/1/commands' && result !== null) return route.fulfill({ json: result });
    if (pathname in json) return route.fulfill({ json: json[pathname] });
    const prefix = Object.keys(ROUTES).find((p) => p.endsWith('/') && pathname.startsWith(p));
    if (prefix !== undefined) return route.fulfill({ json: ROUTES[prefix] });
    return route.fulfill({ status: 404, body: '' });
  });
}

const settle = (page) => page.waitForTimeout(60);

/** Goes on through the talk until its last line: the account book closed, "Go on" tapped while lines remain. */
async function read(page) {
  for (let i = 0; i < 40; i++) {
    const book = page.locator('[data-action="close_book"]');
    if (await book.count() > 0) { await book.click(); await settle(page); continue; }
    const more = await page.evaluate(() => [...document.querySelectorAll('.slip .pips i')].some((p) => !p.classList.contains('on')));
    if (!more) return;
    await page.click('[data-action="go_on"]');
    await settle(page);
  }
  throw new Error('the talk never reached its last line');
}

/** Taps a guided First's lit control until its walk-through ends on the way back. */
async function walk(page) {
  for (let i = 0; i < 60; i++) {
    if (await page.locator('.done [data-action="back_to_room"]').count() > 0) return;
    await page.locator('.target:not([aria-disabled]):visible').first().click({ timeout: 5000 });
    await settle(page);
  }
  throw new Error('the walk-through never ended');
}

async function drawn(browser, screen, [width, height], plant) {
  const page = await browser.newPage({ viewport: { width, height } });
  await stub(page, screen);
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.counter');
  await settle(page);
  for (const step of screen.steps) {
    if (step.do === 'read') await read(page);
    else if (step.do === 'walk') await walk(page);
    else if (step.do === 'wait') await page.waitForSelector(step.for);
    else { await page.locator(`[data-action="${step.action}"]`).first().click(); await settle(page); }
  }
  if (plant !== undefined) await page.evaluate(plant);
  if (process.env.SHOTS !== undefined && plant === undefined) {
    mkdirSync(process.env.SHOTS, { recursive: true });
    await page.screenshot({ path: `${process.env.SHOTS}/${screen.name.replace(/[^a-z0-9]+/gi, '-')}-${width}.png` });
  }
  const got = await page.evaluate(collect);
  await page.close();
  return violations(got, ACTIONS, labelOf);
}

/** Breakages put into a drawn screen, each of which the gate must report: [screen, change]. */
const PLANTS = {
  'Go on moved into the choices row': ['first visit, mid-lines', () => document.querySelector('.choices').append(document.querySelector('[data-action="go_on"]'))],
  'a choice relabelled': ['diagnosis decision', () => { document.querySelector('[data-action="turn_down"]').textContent = 'Send them off'; }],
  'two choices with one outcome': ['diagnosis decision', () => {
    const extra = document.querySelector('[data-action="turn_down"]').cloneNode();
    Object.assign(extra.dataset, { action: 'let_go', fill: '{"who":"them"}' });
    extra.textContent = 'Let them go';
    document.querySelector('.choices').append(extra);
  }],
  'a button written outside the vocabulary': ['diagnosis decision', () => document.querySelector('.choices').append(Object.assign(document.createElement('button'), { textContent: 'Maybe later' }))],
  'a hand-over button back on the wall': ['the tea made for Bryony: her note says when she calls back', () => {
    const note = document.querySelector('[data-region="wall"] .note');
    const hand = Object.assign(document.createElement('button'), { textContent: 'Hand over' });
    Object.assign(hand.dataset, { action: 'note_hand_over', fill: JSON.stringify({ visit: note.dataset.visit }) });
    note.append(hand);
  }],
  'a note\'s set-aside drawn twice': ['owed remedy on the shelf, nothing set aside', () => {
    const aside = document.querySelector('[data-action="set_aside"]');
    aside.after(aside.cloneNode(true));
  }],
  'End live while Go on passes the slot': ['resting, the slot done', () => {
    document.querySelector('[data-action="end_slot"]').removeAttribute('aria-disabled');
  }],
  'a stood-down End without its name': ['resting, the slot done', () => {
    document.querySelector('[data-stood-down]').removeAttribute('aria-label');
  }],
  'a greyed control without its name': ['introduce: the bar greyed at the opening', () => {
    document.querySelector('[data-greyed]').removeAttribute('aria-label');
  }],
  'Menu greyed': ['introduce: the bar greyed at the opening', () => { document.querySelector('[data-action="menu"]').dataset.greyed = 'menu'; }],
  'a bar control drawn twice': ['resting, with a commission on the wall', () => {
    const calendar = document.querySelector('[data-action="open_calendar"]');
    calendar.after(calendar.cloneNode(true));
  }],
};

/** One screen's line and whether it keeps the rule (an xfail screen keeps it by failing exactly as expected). */
function verdict(screen, size, found) {
  const where = `${size[0]} wide, ${screen.name}`;
  if (screen.xfail === undefined) return [found.length === 0, `${where}: ${found.length === 0 ? 'ok' : found.join('; ')}`];
  const as = found.length === 1 && found[0] === screen.expect;
  const why = as ? `xfail (${screen.xfail})` : found.length === 0 ? `XPASS (strict): ${screen.xfail} keeps the rule now, so remove the mark`
    : `fails otherwise: ${found.join('; ')}`;
  return [as, `${where}: ${why}`];
}

const jobs = SIZES.flatMap((size) => [
  ...SCREENS.map((screen) => async (browser) => verdict(screen, size, await drawn(browser, screen, size))),
  ...Object.entries(PLANTS).map(([name, [on, plant]]) => async (browser) => {
    const caught = await drawn(browser, SCREENS.find((s) => s.name === on), size, plant);
    return [caught.length > 0, `${size[0]} wide, plant "${name}": ${caught.length > 0 ? 'caught' : 'MISSED'}`];
  }),
]);

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const results = new Array(jobs.length);
let next = 0;
const worker = async () => {
  while (next < jobs.length) {
    const i = next++;
    results[i] = await jobs[i](browser).catch((e) => [false, `job ${i}: ${String(e.message).split('\n')[0]}`]);
  }
};
await Promise.all(Array.from({ length: 6 }, worker));
await browser.close();
for (const [, line] of results) console.log(line);
process.exit(results.every(([ok]) => ok) ? 0 : 1);
