// A greyed "Settle on it" says what it still wants (#625): the line shows while the commit is greyed, names the pick that
// is absent, and is gone once both are picked. The condition's column head also takes hover and focus as a remedy does.
// SHOTS=<dir> saves a picture of the line showing. Usage: npm run build && node render/settle-line.mjs
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SCREENS } from './screens.mjs';
import { reach, settle, stub } from './stage.mjs';

const screen = SCREENS.find((s) => s.name === 'diagnosis decision');
const steps = [...screen.steps, { do: 'tap', action: 'look_into_it' }];
const WANT = [
  ['', 'Choose which it is, and what to give.'],
  ['.pick', 'Choose what to give.'],
  ['.remedy', null],
];
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
await stub(page, screen);
await reach(page, { ...screen, steps });
const text = () => page.evaluate(() => document.querySelector('.dx-foot .missing')?.textContent ?? null);
const greyed = () => page.evaluate(() => document.querySelector('[data-action="settle_on_it"]').getAttribute('aria-disabled') === 'true');
const lines = [];
let ok = true;
const check = (what, good) => { ok = ok && good; lines.push(`${good ? 'ok' : 'FAIL'} ${what}`); };
for (const [pick, want] of WANT) {
  if (pick !== '') { await page.locator(`.dx ${pick}`).first().click(); await settle(page); }
  const got = await text();
  check(`after ${pick || 'nothing'}: line ${JSON.stringify(got)}, settle ${await greyed() ? 'greyed' : 'allowed'}`, got === want && (want === null) === !(await greyed()));
  if (want !== null && process.env.SHOTS !== undefined && pick === '') {
    mkdirSync(process.env.SHOTS, { recursive: true });
    await page.screenshot({ path: `${process.env.SHOTS}/settle-line.png` });
  }
}
// Hover and focus read the same on a column head as on a remedy card.
const look = (sel, state) => page.evaluate(([s, st]) => {
  const c = getComputedStyle(st === 'focus' ? document.activeElement : document.querySelector(`.dx ${s}`));
  return st === 'focus' ? c.outlineStyle + c.outlineWidth : c.getPropertyValue('--fr');
}, [sel, state]);
await page.keyboard.press('Shift');
await page.locator('.dx .pick').first().focus();
const pickFocus = await look('.pick', 'focus');
await page.locator('.dx .remedy').first().focus();
const remedyFocus = await look('.remedy', 'focus');
check(`focus ring: head ${pickFocus}, remedy ${remedyFocus}`, pickFocus === remedyFocus && !pickFocus.startsWith('none'));
await page.hover('.dx .pick:not(.set)');
const pickHover = await look('.pick:not(.set)', 'hover');
await page.hover('.dx .remedy:not(.set)');
const remedyHover = await look('.remedy:not(.set)', 'hover');
check(`hover frame: head ${pickHover}, remedy ${remedyHover}`, pickHover === remedyHover && pickHover !== '');
await browser.close();
for (const l of lines) console.log(l);
process.exit(ok ? 0 : 1);
