// Everything fits at a larger text size on a big screen (#548): every screen, at the desk screens and browser zooms players
// use, in both fonts and at every text size, shows every line and every control whole, spilling over no other part of the
// room, and the page never scrolls
// (render/fit/fit-check.mjs says what that means). Viewports are a maximized browser's page area: the screen in CSS pixels
// less a taskbar and the browser's bar, divided by the zoom. The layout keys only on that size, so a 4K screen at 200%
// scaling is drawn once, as 1920 wide. Each screen is reached once per viewport, then every text size and font is chosen
// on it the way Settings chooses them (shell/prefs.ts's `choose`). A 4K screen has the room to show every screen whole,
// so there even a box that scrolls its own contents fails.
// CI walks one screen of each kind at the tightest sizes and the largest text, and planted breakages prove it can fail.
// ALL=1 walks every screen at every viewport, size and font (the survey: minutes, not CI). ONLY=<regex> narrows either.
// INNER=1 lists inner scrolls at every viewport, not only 4K.
// SHOTS=<dir> saves a picture of each failing screen. Usage: npm run build && node render/fit/fit.mjs
import { build } from 'esbuild';
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { coveredBy, cutOff, innerScrolls, pastOwnBox, pastSheet, spills, splitWords } from './fit-check.mjs';
import { afterHeld } from './held.mjs';
import { FRONT, OPENING, SLIPS, frontStub } from './fit-front.mjs';
import { SCREENS } from '../screens.mjs';
import { reach, stub } from '../stage.mjs';

/** [name, CSS width, CSS height, device pixel ratio, 'column' when the layout is the phone's scrolling column]: 4K at 100/150/200% and a 1080p laptop, at browser zoom 100/125/150%. */
const VIEWPORTS = [
  ['4K 100%', 3840, 2030, 1], ['4K full screen', 3840, 2160, 1], ['4K 100% zoom 125', 3072, 1624, 1.25],
  ['4K 150%', 2560, 1310, 1.5], ['4K 100% zoom 150', 2560, 1353, 1.5], ['4K 150% zoom 125', 2048, 1048, 1.875],
  ['1080p (4K 200%)', 1920, 950, 1], ['1080p full screen', 1920, 1080, 1], ['4K 150% zoom 150', 1707, 873, 2.25],
  ['1080p zoom 125', 1536, 760, 1.25], ['1280 desktop', 1280, 800, 1], ['1080p zoom 150', 1280, 633, 1.5], ['phone zoom 150', 260, 563, 1.5, 'column'], ['phone', 390, 844, 1, 'column'],
];
const PREFS = ['normal', 'large', 'larger'].flatMap((size) => ['pixel', 'plain'].map((font) => ({ size, font })));
const ALL = [...SCREENS, ...SLIPS, ...FRONT, ...OPENING];

/** What a 390-wide phone at 150% browser zoom (260x563) is walked on: the counter, a cart afternoon's supplies sheet, lot cards and
 * payment prompt, the End sheet, the mortar, the threading, bottle and unthreading screens, the back room, the window
 * and the diagnosis table. */
const NOTES = ['wall note, a move offered', 'wall note, the next cart', 'wall note, the cart missed', 'wall note, the book away', 'wall note, two hands', 'wall note, every line at once'];
/** The smallest text: a sheet's width is in ems, so its ring (drawn in pixels) crowds it most there. */
const SMALLEST = [{ size: 'normal', font: 'pixel' }];
const RING_SHEET = 'the ring sheet of a ring let out in part';
const RING_SHEETS = [RING_SHEET, 'the ring sheet of a renewal'];
const PHONE_PREFS = [{ size: 'larger', font: 'pixel' }, { size: 'larger', font: 'plain' }];
const PHONE = ['resting, with a commission on the wall', ...NOTES, 'resting, the fullest stock', 'supplies', 'supplies, paying', 'end of the slot', 'end of the slot, a cart missed', 'mortar', 'mortar, asking who the tea is for',
  'threading', 'bottle', 'bottle, walked through', 'unthreading', 'unthreading, walked through', 'grimoire',
  'calendar, a rumour on the crowded day', 'back room', 'back room, every place dressed', 'back room, a slack ring', 'back room, six slack rings', 'back room, a one-tap releasing', 'window', 'diagnosis', 'diagnosis, the ring case', 'diagnosis, walked through'];

/** CI's walk: the 1080p laptop and the smallest art scale (whose type floor makes text the largest share of the screen),
 * at the largest text in both fonts, over one screen of each kind. Everything else scales with the art, so 4K draws the
 * laptop's layout larger; the survey walks it. */
const CI = {
  views: ['1080p (4K 200%)', '1080p zoom 150'],
  prefs: [{ size: 'larger', font: 'pixel' }, { size: 'larger', font: 'plain' }],
  screens: ['the longest line said', 'the longest line narrated', 'the longest line said, with choices', 'trade decision',
    'resting, with a commission on the wall', 'resting, the fullest stock', 'resting, the fullest stock, every place dressed', 'back room, every place dressed', 'end of the slot', 'the end card', 'calendar, a wait\'s costs',
    'mortar, asking who the tea is for', 'supplies', 'grimoire', 'window', 'shelves', 'back room, a slack ring', 'back room, six slack rings', 'threading',
    'diagnosis', 'bottle', 'forgetting', 'unthreading', 'the lane', 'Settings', 'Settings, credits', 'saves',
    'another device', 'opening, naming the shop', 'opening, its last line'],
  /** [view, screen, text sizes (the CI's by default)] walked besides: the calendar the owner reported, and the wall at its fullest, at 4K, where nothing may scroll; the
   * largest ring's sheet on the desktop screens tall enough to draw that ring at its largest. */
  extra: [...PHONE.map((on) => ['phone zoom 150', on]), ['phone', 'diagnosis, the ring case'], ['phone zoom 150', 'diagnosis, the ring case', SMALLEST], ...RING_SHEETS.map((on) => ['phone zoom 150', on, [...SMALLEST, ...PHONE_PREFS]]), ['1280 desktop', RING_SHEET, SMALLEST], ['1080p full screen', RING_SHEET, SMALLEST], ['1280 desktop', 'the ring sheet of a renewal', SMALLEST], ['4K 100%', 'calendar, a wait\'s costs'], ['4K full screen', 'calendar'], ['4K 100%', 'back room, six slack rings'],
    ['4K full screen', 'back room, six slack rings']],
};

/** Today's breakages put back, each on a screen and view where it hides something: [screen, view, CSS, text sizes (the CI's first by default)]. */
const PLANTS = {
  'a rumour that will not wrap, on the phone\'s crowded day': ['calendar, a rumour on the crowded day', 'phone zoom 150', '.week .said i { white-space: nowrap !important; }', { size: 'larger', font: 'pixel' }],
  'the calendar at its old width, uncapped': ['calendar, a wait\'s costs', '1080p zoom 150',
    '.calendar-sheet { width: min(92vw, 56em) !important; max-height: none !important; } .calendar-sheet > .cal { overflow: visible !important; }'],
  'the diagnosis in one column': ['diagnosis', '1080p (4K 200%)',
    '[data-layout="wide"] .dx { grid-template-columns: minmax(0, 1fr) !important; grid-template-areas: none !important; } [data-layout="wide"] .dx > * { grid-area: auto !important; }'],
  'the ring case\'s headers in boxes narrower than their words': ['diagnosis, the ring case', 'phone zoom 150',
    '[data-layout="tall"] .dx-table .cond { flex: 0 0 2.5em !important; min-width: 0 !important; }'],
  'the ring case\'s headers with no hyphens in boxes too narrow for them': ['diagnosis, the ring case', 'phone zoom 150',
    '[data-layout="tall"] .dx-table .cond { flex: 0 0 3.5em !important; min-width: 0 !important; } .dx-table .cond .obj { hyphens: none !important; }'],
  'the workings\' surface taller than its screen': ['threading', '1080p (4K 200%)', '.th { box-sizing: content-box !important; }'],
  'the end card laid over the counter top': ['the end card', '1080p zoom 150',
    '.ledger-col > .end-card { position: fixed !important; left: 2vw !important; top: 55vh !important; width: 60vw !important; }'],
  'the ring sheet at its old width, narrower than its ring': [RING_SHEET, '1280 desktop',
    '.ring-sheet { width: min(92vw, 30em) !important; min-width: 0 !important; max-width: none !important; }', SMALLEST[0]],
  'the ring sheet on a phone as it was, its ring holding it wider than the screen': ['the ring sheet of a renewal', 'phone zoom 150',
    '.ring-sheet { overflow: visible !important; max-height: none !important; } .ring-sheet .ring-cord { overflow: visible !important; max-width: none !important; }', SMALLEST[0]],
  'the ring sheet clipped short, its buttons out of reach': [RING_SHEET, 'phone zoom 150', '.ring-sheet { max-height: 12em !important; overflow: hidden !important; }', SMALLEST[0]],
  'the talk slip clipping its line': ['the longest line said', '1080p (4K 200%)', '.slip { max-height: 6em; overflow: hidden; }'],
  'the notes run out of the ledger over the bar, unclipped': ['resting, with a commission on the wall', '1080p (4K 200%)',
    '.ledger-col { overflow: visible !important; align-content: end !important; } .ledger-col > .ledger { margin-bottom: -4em; }'],
  'the phone\'s ledger pushed out past the screen\'s edge': ['resting, with a commission on the wall', 'phone zoom 150', '.ledger-col { position: relative !important; left: 8em !important; }'],
  'the End label taller than the bar': ['resting, the fullest stock', 'phone zoom 150', 'nav.shelf.region span { line-height: 2 !important; }'],
  'a new clip on the screen that holds one': ['resting, the fullest stock', 'phone zoom 150', '.plaque, .slip { position: relative !important; left: 9em !important; }'],
  'the week scrolling with its scrollbar hidden': ['calendar, a wait\'s costs', '1080p zoom 150', '.calendar-sheet > .cal { scrollbar-width: none; }'],
  'the 4K calendar with tall leaves and the wait under the week': ['calendar, a wait\'s costs', '4K 100%',
    '.calendar-sheet { gap: 1em !important; padding: 1em !important; } .calendar-sheet .week .leaf { min-height: 9em !important; } [data-layout="wide"] .calendar-sheet .wait-detail { display: grid !important; }'],
};

/** The diagnosis table, whose words must show whole in their own boxes. */
const TABLE = '.dx-table';
const STILL = '*, *::before, *::after { animation: none !important; transition: none !important; }';
const prefsModule = (await build({ entryPoints: ['src/shell/prefs.ts'], bundle: true, format: 'iife', globalName: 'gbPrefs', write: false, logLevel: 'warning' })).outputFiles[0].text;
const view = (name) => VIEWPORTS.find((v) => v[0] === name);
const screen = (name) => ALL.find((s) => s.name === name) ?? (() => { throw new Error(`no screen named "${name}"`); })();

async function open(browser, [, width, height, dpr, column], target) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: dpr });
  if (target.front === undefined) { await stub(page, target); await reach(page, target); } else { await frontStub(page); await target.front(page); }
  if (target.after !== undefined) await page.evaluate(...target.after);
  page.covers = target.covers;
  page.column = column !== undefined;
  await page.addStyleTag({ content: STILL });
  await page.addScriptTag({ content: prefsModule });
  return page;
}

/** Chooses a text size and font as Settings does, waits for the face and the redraw, and reads what is cut off. */
async function measure(page, prefs) {
  await page.evaluate(async ({ size, font }) => {
    const root = document.documentElement;
    gbPrefs.choose(root, 'size', size);
    gbPrefs.choose(root, 'font', font);
    await document.fonts.ready;
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  }, prefs);
  return [...(await page.evaluate(cutOff, page.column)), ...(await page.evaluate(spills)), ...(await page.evaluate(pastSheet, '.ring-sheet')),
    ...(await page.evaluate(pastOwnBox, TABLE)), ...(await page.evaluate(splitWords, TABLE))];
}

/** What is cut off at `v`, and at 4K any box that scrolls its own contents too. */
async function read(page, v, prefs) {
  const found = [...await measure(page, prefs), ...(page.covers === undefined ? [] : await page.evaluate(coveredBy, page.covers))];
  if (!v[0].startsWith('4K') && process.env.INNER === undefined) return found;
  return [...found, ...(await page.evaluate(innerScrolls)).map((box) => `${box} scrolls inside the screen`)];
}

async function shoot(page, target, v, prefs) {
  mkdirSync(process.env.SHOTS, { recursive: true });
  await page.screenshot({ path: `${process.env.SHOTS}/${target.name.replace(/[^a-z0-9]+/gi, '-')}-${v[1]}-${prefs.size}-${prefs.font}.png` });
}

/** One screen at one viewport, under each of `prefsList`: a [kept, line] per choice. */
async function walk(browser, v, target, prefsList) {
  const page = await open(browser, v, target);
  const out = [];
  for (const prefs of prefsList) {
    const found = afterHeld(await read(page, v, prefs), v[0], target.name);
    if (process.env.SHOTS !== undefined && found.length > 0) await shoot(page, target, v, prefs);
    out.push([found.length === 0, `${v[0]}, ${prefs.size} ${prefs.font}, ${target.name}: ${found.length === 0 ? 'ok' : found.join('; ')}`]);
  }
  await page.close();
  return out;
}

async function planted(browser, name, [on, at, css, prefs = CI.prefs[0]]) {
  const page = await open(browser, view(at), screen(on));
  await page.addStyleTag({ content: css });
  const found = afterHeld(await read(page, view(at), prefs), at, on);
  await page.close();
  return [[found.length > 0, `plant "${name}": ${found.length > 0 ? 'caught' : 'MISSED'}`]];
}

const all = process.env.ALL !== undefined;
const only = (where) => process.env.ONLY === undefined || new RegExp(process.env.ONLY).test(where);
const prefsList = all ? PREFS : CI.prefs;
const jobs = [];
for (const v of all ? VIEWPORTS : CI.views.map(view)) for (const target of all ? ALL : CI.screens.map(screen)) {
  const mine = prefsList.filter((p) => only(`${v[0]}, ${p.size} ${p.font}, ${target.name}`));
  if (mine.length > 0) jobs.push((b) => walk(b, v, target, mine));
}
if (!all) for (const [at, on, prefs = CI.prefs] of CI.extra) if (only(`${at}, ${prefs[0].size}, ${on}`)) jobs.push((b) => walk(b, view(at), screen(on), prefs));
if (!all && process.env.ONLY === undefined) for (const [name, plant] of Object.entries(PLANTS)) jobs.push((b) => planted(b, name, plant));

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const results = [];
let next = 0;
const worker = async () => {
  while (next < jobs.length) {
    const i = next++;
    results.push(...await jobs[i](browser).catch((e) => [[false, `job ${i}: ${String(e.message).split('\n')[0]}`]]));
  }
};
await Promise.all(Array.from({ length: 6 }, worker));
await browser.close();
for (const [, line] of results) console.log(line);
process.exit(results.every(([ok]) => ok) ? 0 : 1);
