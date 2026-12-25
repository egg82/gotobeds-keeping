// Night actions the server would refuse at no cost are greyed, not left to shake (#647). Renew on the wall is greyed with a
// line keyed on the server's refusal code and live (no line) when workable; "Light the bundle" is greyed on an unguided plan
// that does not forget, its status line beside the plan saying why, and live on one that does. A greyed counter control
// tapped early has the focus back once its sheet is closed.
// SHOTS=<dir> saves the greyed Renew and the greyed Light the bundle at 390. Usage: npm run build && node render/greyed-actions.mjs
import { mkdirSync, readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ROUTES, SCREENS, startState } from './screens.mjs';
import { reach, settle, stub } from './stage.mjs';

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = true;
const check = (what, good) => { ok = ok && good; lines.push(`${good ? 'ok' : 'FAIL'} ${what}`); };
const shot = async (page, name) => {
  if (process.env.SHOTS === undefined) return;
  mkdirSync(process.env.SHOTS, { recursive: true });
  await page.screenshot({ path: `${process.env.SHOTS}/${name}.png` });
};

const renew = SCREENS.find((s) => s.name === 'back room, a slack ring');
for (const [refused, want, greyed] of [['not_night', 'Rings are tied again at night.', true],
  ['not_enough_hours', 'Not enough of the night is left to tie it again.', true], ['slot_closed', 'Nothing more can be done tonight.', true], [null, null, false]]) {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await stub(page, renew);
  const state = startState(renew);
  state.wall = state.wall.map((r) => (r.renewal === null ? r : { ...r, renewal: { ...r.renewal, workable: refused === null, refused } }));
  await page.route(/\/api\/saves\/\d+\/state/, (route) => route.fulfill({ json: state }));
  await reach(page, renew);
  const got = await page.evaluate(() => ({
    line: document.querySelector('.renew-bar .why')?.textContent ?? null,
    greyed: document.querySelector('[data-action="renew"]')?.getAttribute('aria-disabled') === 'true',
  }));
  check(`Renew refused ${refused}: line ${JSON.stringify(got.line)}, ${got.greyed ? 'greyed' : 'live'}`, got.line === want && got.greyed === greyed);
  if (refused === 'not_night') await shot(page, 'renew-greyed-390');
  await page.close();
}

const forget = SCREENS.find((s) => s.name === 'forgetting');
const unguided = { ...ROUTES['/api/forgettings/'], guide: [] };
for (const [name, taps, greyed] of [['spoiled', ['light-door'], true], ['smoulders', ['light-wed'], true],
  ['forgets', ['light-door', 'tie-door_son'], false]]) {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await stub(page, forget);
  await page.route('**/api/forgettings/**', (route) => route.fulfill({ json: unguided }));
  await reach(page, forget);
  for (const key of taps) { await page.click(`[data-key="${key}"]`); await settle(page); }
  const got = await page.evaluate(() => document.querySelector('[data-action="light_bundle"]')?.getAttribute('aria-disabled') === 'true');
  check(`Light the bundle, plan ${name}: ${got ? 'greyed' : 'live'}`, got === greyed);
  if (name === 'spoiled') await shot(page, 'light-greyed-390');
  await page.close();
}
const early = JSON.parse(readFileSync('test/intro/fixtures/opening.json', 'utf8'));
const tapped = JSON.parse(readFileSync('test/intro/fixtures/calendar_tapped.json', 'utf8'));
{
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await stub(page, renew);
  await page.route(/\/api\/saves\/\d+\/state/, (route) => route.fulfill({ json: { ...early, opening: null, you: { ...early.you, name: 'Ysolde' } } }));
  await page.route(/\/api\/saves\/\d+\/commands/, (route) => route.fulfill({ json: tapped }));
  await reach(page, { steps: [] });
  await page.focus('[data-action="open_calendar"][data-greyed]');
  await page.keyboard.press('Enter');
  await page.waitForSelector('.calendar-sheet');
  await page.keyboard.press('Escape');
  await page.waitForSelector('.calendar-sheet', { state: 'detached' });
  const at = await page.evaluate(() => document.activeElement?.getAttribute('data-action') ?? document.activeElement?.tagName);
  check(`a greyed calendar closed leaves the focus on ${at}`, at === 'open_calendar');
  await page.close();
}
await browser.close();
for (const l of lines) console.log(l);
process.exit(ok ? 0 : 1);
