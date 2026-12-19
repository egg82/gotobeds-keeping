// A real-browser check of the diagnosis grid's own words on a 390-wide phone, at every text size the menu offers and in both
// fonts: no word of a row name, a column heading, an answer button or a cell breaks inside itself, none is wider than its box,
// and none comes within GAP px of its box's edge. It walks Tom's green ache, then the cases whose condition names hold the
// widest and the longest word and the one whose row names do (test/diagnosis/fixtures/capture_grid.py picks them). The page is the built
// bundle with its API stubbed from captured case views, so it needs no server and no bought art. GRID_CASES=<file> walks the cases of another file (a survey of every case: minutes).
// Usage: npm run build && node render/fit/grid-words.mjs
import { readFileSync } from 'node:fs';
import { build } from 'esbuild';
import { chromium } from 'playwright-core';
import { reach, stub } from '../stage.mjs';
import { startState } from '../screens.mjs';

const CASES = JSON.parse(readFileSync(process.env.GRID_CASES ?? 'test/diagnosis/fixtures/grid_cases.json', 'utf8'));
const SCREEN = { name: 'diagnosis', state: 'counter/fixtures/bryony_state', steps: [{ do: 'read' }, { do: 'tap', action: 'look_into_it' }] };
const CASE_PATH = `/api/saves/1/cases/${startState(SCREEN).counter.beat}`;
const PHONE = [390, 844];
const SIZES = ['normal', 'large', 'larger'];
const FONTS = ['pixel', 'plain'];
const PREFS = (await build({ entryPoints: ['src/shell/prefs.ts'], bundle: true, format: 'iife', globalName: 'gbPrefs', write: false, logLevel: 'warning' })).outputFiles[0].text;
const GAP = 2; // CSS px: the least between a word and the outer edge of the box that holds it (a button's frame and its dotted line are inside that edge)
const LABELS = { 'row name': '.dx-table .feature .name', 'column heading': '.dx-table .cond .obj', 'answer button': '.dx-table .feature .marks .obj', 'cell': '.dx-table .cell' };
const BOXES = { 'row name': 'th', 'column heading': 'button, [role="button"], .obj', 'answer button': 'button, [role="button"], .obj', 'cell': 'td' };

/** What is wrong with the grid's words: a word split over two lines, a word out of its box, a word within `gap` of its box's edge.
 * Runs inside the page. */
function measure({ labels, boxes, gap }) {
  const out = [];
  const range = document.createRange();
  for (const [kind, sel] of Object.entries(labels)) {
    const found = [...document.querySelectorAll(sel)];
    if (found.length === 0) out.push(`no ${kind} found`);
    for (const label of found) {
      const box = label.closest(boxes[kind]).getBoundingClientRect();
      const walker = document.createTreeWalker(label, NodeFilter.SHOW_TEXT);
      for (let t = walker.nextNode(); t !== null; t = walker.nextNode()) {
        for (const m of t.textContent.matchAll(/[^\s-]+-?/g)) {
          range.setStart(t, m.index);
          range.setEnd(t, m.index + m[0].length);
          const rects = [...range.getClientRects()].filter((r) => r.width > 0.5 && r.height > 0.5);
          const word = `${kind} "${m[0]}"`;
          if (new Set(rects.map((r) => Math.round(r.top))).size > 1) { out.push(`${word} breaks inside itself`); continue; }
          const by = Math.max(0, ...rects.map((r) => Math.max(box.left - r.left, r.right - box.right)));
          if (by > 0) out.push(`${word} is ${Math.round(by)}px out of its box`);
          else if (rects.some((r) => r.left - box.left < gap || box.right - r.right < gap)) out.push(`${word} touches the edge of its box`);
        }
      }
    }
  }
  return [...new Set(out)];
}

async function walk(browser, id, plant) {
  const page = await browser.newPage({ viewport: { width: PHONE[0], height: PHONE[1] } });
  await stub(page, SCREEN);
  await page.route(`**${CASE_PATH}`, (route) => route.fulfill({ json: CASES[id] }));
  await reach(page, SCREEN);
  await page.addStyleTag({ content: '*, *::before, *::after { animation: none !important; transition: none !important; }' });
  if (plant !== undefined) await page.addStyleTag({ content: plant });
  await page.addScriptTag({ content: PREFS });
  const lines = [];
  const width = await page.evaluate(() => document.documentElement.clientWidth);
  if (width !== PHONE[0]) lines.push([false, `${id}: laid out at ${width}, not ${PHONE[0]}`]);
  for (const font of FONTS) for (const size of SIZES) {
    await page.evaluate(async (p) => {
      gbPrefs.choose(document.documentElement, 'size', p.size);
      gbPrefs.choose(document.documentElement, 'font', p.font);
      await document.fonts.ready;
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    }, { size, font });
    const problems = await page.evaluate(measure, { labels: LABELS, boxes: BOXES, gap: GAP });
    lines.push([problems.length === 0, `${id}, ${size} ${font}: ${problems.length === 0 ? 'ok' : problems.join('; ')}`]);
    if (plant !== undefined && problems.length > 0) break;
  }
  await page.close();
  return lines;
}

/** The three faults of #1238 put back, each on its own: [case, CSS]. Each must be caught. */
const PLANTS = {
  'a row name in a column too narrow for its words, broken anywhere': ['ache_stiff_green', '.dx-table .feature .name { max-width: 3em !important; overflow-wrap: anywhere !important; }'],
  'headings in boxes narrower than their words': ['ache_stiff_green', '.dx-table .cond { flex: 0 0 3em !important; min-width: 0 !important; }'],
  'answer buttons as wide as their words': ['ache_stiff_green', '.dx-table .feature .marks .obj { flex: 0 0 1.9em !important; min-width: 0 !important; padding-inline: 0 !important; }'],
};

const ids = Object.keys(CASES);
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const results = [];
for (const id of ids) results.push(...await walk(browser, id));
for (const [name, [id, css]] of Object.entries(PLANTS)) {
  const caught = (await walk(browser, id, css)).filter(([ok]) => !ok);
  results.push([caught.length > 0, `plant "${name}": ${caught.length > 0 ? `caught (${caught[0][1]})` : 'MISSED'}`]);
}
await browser.close();
for (const [, line] of results) console.log(line);
process.exit(results.every(([ok]) => ok) ? 0 : 1);
