// A second press of End cannot end the next slot (#1209). End is pressed twice in quick succession on a stubbed API that
// answers a command with the slot after it and refuses (409) a command sent against an old log length, as the server does;
// the second preview comes back while the first command's nightfall is running. Whatever the second press does, exactly
// one end_slot may reach the server, and no sheet for the old slot may be left over the new one.
// Usage: npm run build && node render/time/end-twice.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { settle, stub } from '../stage.mjs';

const load = (path) => JSON.parse(readFileSync(`test/${path}.json`, 'utf8'));
const screen = SCREENS.find((s) => s.name === 'end of the slot');
const RESULT = load('counter/fixtures/end_slot_result');
const START = load('counter/fixtures/empty_counter').state.commands;
const CASES = [
  { name: 'with a sheet', preview: load('counter/fixtures/end_slot_preview_morning'), first: 80, second: 600, goes: true },
  { name: 'without a sheet', preview: load('counter/fixtures/end_slot_preview_afternoon'), first: 0, second: 500, goes: false },
];

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const failures = [];
for (const c of CASES) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await stub(page, screen);
  let log = START;
  let previews = 0;
  const sent = [];
  await page.route(/\/api\/saves\/\d+\/end-slot-preview/, async (route) => {
    await new Promise((done) => setTimeout(done, previews++ === 0 ? c.first : c.second));
    await route.fulfill({ json: c.preview });
  });
  await page.route(/\/api\/saves\/\d+\/commands/, (route) => {
    const body = route.request().postDataJSON();
    sent.push(`${body.kind}@${body.after}`);
    if (body.after !== log) return route.fulfill({ status: 409, json: { error: 'stale' } });
    log = RESULT.state.commands;
    return route.fulfill({ json: RESULT });
  });
  await page.goto('http://gb.test/');
  await page.click('[data-plate="door"]');
  await page.waitForSelector('.counter');
  await settle(page);
  await page.evaluate(() => { const end = document.querySelector('[data-action="end_slot"]'); end.click(); end.click(); });
  if (c.goes) {
    await page.waitForSelector('[data-action="end_slot_go"]');
    await page.evaluate(() => document.querySelector('[data-action="end_slot_go"]').click());
  }
  await page.waitForTimeout(2000);
  const sheets = await page.locator('.end-sheet').count();
  const ends = sent.filter((s) => s.startsWith('end_slot')).length;
  const good = ends === 1 && sheets === 0;
  if (!good) failures.push(`${c.name}: end_slot sent ${ends} times (${sent.join(', ')}), ${sheets} end sheets left open`);
  console.log(`${good ? 'ok' : 'FAIL'} ${c.name}: sent ${sent.join(', ')}; sheets open ${sheets}`);
  await page.close();
}
await browser.close();
process.exit(failures.length === 0 ? 0 : 1);
