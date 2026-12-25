// A sheet whose table will not load says so inside itself: the shop's line lies within the sheet, clear of its title and
// its Close.
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const SHEETS = [['calendar', /\/(schedule|waitable)/, 'open_calendar'], ['grimoire', /\/grimoire/, 'open_grimoire']];
const browser = await chromium.launch();
const failures = [];
for (const [width, height] of [[360, 780], [1280, 800]]) {
  for (const [name, path, open] of SHEETS) {
    const page = await browser.newPage({ viewport: { width, height } });
    const screen = { ...SCREENS.find((s) => s.name === name), steps: [] };
    await stub(page, screen);
    await reach(page, screen);
    await page.route(path, (route) => route.fulfill({ status: 503, json: { error: 'x' } }));
    await page.click(`[data-action="${open}"]`);
    await page.waitForSelector('.notice');
    await settle(page);
    const wrong = await page.evaluate(() => {
      const box = (s) => document.querySelector(s).getBoundingClientRect();
      const [line, sheet] = [box('.notice'), box('.sheet')];
      const over = (s) => { const b = box(s); return line.left < b.right && line.right > b.left && line.top < b.bottom && line.bottom > b.top; };
      if (line.left < sheet.left || line.right > sheet.right || line.top < sheet.top || line.bottom > sheet.bottom) return 'outside the sheet';
      return over('.sheet-head b') || over('.sheet-head .close') ? 'over its head' : null;
    });
    if (wrong !== null) failures.push(`${name} at ${width}: the line is ${wrong}`);
    await page.close();
  }
}
await browser.close();
if (failures.length > 0) throw new Error(failures.join('\n'));
console.log('ok unread lines inside their sheets');
