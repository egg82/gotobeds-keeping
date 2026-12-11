// The cart afternoon's counter (#828): the slip says the cart is in, Supplies glows while a lot is unbought and not otherwise,
// the lots are cards each naming its hours, a Buy opens the payment prompt, and a bought lot offers no Buy.
// One planted case (the glow removed) must fail the glow check; it stops at that catch.
// Usage: npm run build && node render/cart/supplies.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SCREENS } from '../screens.mjs';
import { reach, settle, stub } from '../stage.mjs';

const named = (name) => SCREENS.find((s) => s.name === name);
const cart = named('supplies');
const PROMPT = 'What goes up to Coldhythe for it?';
const SLIP = "Josiah's cart is in.";
const lines = [];
let ok = true;
const check = (what, good) => { ok = ok && good; lines.push(`${good ? 'ok' : 'FAIL'} ${what}`); };

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const stateJson = (path) => { const d = JSON.parse(readFileSync(`test/${path}.json`, 'utf8')); return d.state ?? d; };

/** The counter on `screen`'s state, its sourcing's `bought` flags set from `bought` (by lot id) when given. */
async function open(screen, bought) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  await stub(page, screen);
  if (bought !== undefined) {
    const state = stateJson(screen.state);
    const sourcing = state.sourcing.map((s) => ({ ...s, bought: bought.includes(s.id) }));
    await page.route('**/api/saves/1/state', (route) => route.fulfill({ json: { ...state, sourcing, opening: null, you: { ...state.you, name: 'Ysolde', gender: 'she' } } }));
  }
  await reach(page, { ...screen, steps: [] });
  return page;
}
const glows = (page) => page.evaluate(() => document.querySelector('[data-action="open_supplies"]').classList.contains('target'));

const page = await open({ ...cart, steps: [] });
check('the slip says the cart is in', (await page.locator('.slip').innerText()).includes(SLIP));
check('Supplies glows with two lots unbought', await glows(page));
await page.locator('[data-action="open_supplies"]').click();
await settle(page);
const titles = await page.locator('.lot-card .makes').allTextContents();
const cards = await page.locator('.lot-card').evaluateAll((cs) => cs.map((c) => ({ text: c.innerText })));
check(`two lot cards titled by the good alone: ${JSON.stringify(titles)}`, JSON.stringify(titles) === JSON.stringify(['Salt, one bag', 'Spirits, one bottle']));
check('each lot card has a Costs one row after Brings, and Takes 1 h as its footer', cards.every((c) => /Brings[\s\S]*Costs one[\s\S]*Takes\s*1 h/.test(c.text)));
const words = await page.locator('[data-action="bring_in"]').allTextContents();
check(`the herb bed says Do it and each lot says Buy: ${JSON.stringify(words)}`, words.length === 3 && words[0] === 'Do it' && words.slice(1).every((w) => w === 'Buy'));
await page.locator('[data-action="bring_in"][data-fill*=\'"verb":"Buy"\']').first().click();
await settle(page);
check('Buy asks what goes up to Coldhythe for it', (await page.locator('.pay-prompt .ask').textContent()) === PROMPT);
await page.close();

const tea = await open(named('mortar, asking who the tea is for'));
check('no cart, Supplies lit but not glowing', await tea.locator('[data-action="open_supplies"].live').count() === 1 && !(await glows(tea)));
await tea.close();

const one = await open(cart, ['carter_order']);
check('one lot of two bought: Supplies still glows', await glows(one));
await one.locator('[data-action="open_supplies"]').click();
await settle(one);
check('the bought lot offers no Buy, the other does', await one.locator('[data-action="bring_in"][data-fill*=\'"verb":"Buy"\']').count() === 1 && await one.locator('.lot-card .bought').count() === 1);
await one.close();

const all = await open(cart, ['carter_order', 'cart_spirits']);
check('every lot bought: Supplies does not glow, and the slip still says the cart is in', !(await glows(all)) && (await all.locator('.slip').innerText()).includes(SLIP));
await all.close();

const planted = await open(cart);
await planted.evaluate(() => document.querySelector('[data-action="open_supplies"]').classList.remove('target'));
check('planted: with the glow removed the glow check fails', !(await glows(planted)));
await planted.close();

await browser.close();
console.log(lines.join('\n'));
if (!ok) process.exit(1);
