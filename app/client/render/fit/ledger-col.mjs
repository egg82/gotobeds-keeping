// A real-browser check of the counter's ledger column on a laptop at 150% browser zoom (1280 x 633): with nobody at the counter
// the plaque takes the column's full width, with a customer it stays beside the face; and with three owed notes under a
// customer's talk the column scrolls, so the last note's "Let it go" can be reached with the wheel and tapped. The page is
// the built bundle with its API stubbed from captured states, so it needs no server and no bought art.
// Usage: npm run build && node render/fit/ledger-col.mjs
import { chromium } from 'playwright-core';
import { reach, stub } from '../stage.mjs';
import { startState } from '../screens.mjs';

const SIZE = { width: 1280, height: 633 };
const EMPTY = { name: 'nobody at the counter', state: 'counter/fixtures/empty_counter', steps: [] };
const CUSTOMER = { name: 'a customer at the counter', state: 'counter/fixtures/bryony_state', steps: [] };
const OWED = { name: 'a customer, three notes owed', state: 'counter/fixtures/owing/wall_note_customer', steps: [{ do: 'read' }] };
const NAMES = ['Bryony Teale', 'Wilf Hart', 'Lettice Crane'];
const LONG_FEAST = "Martinmas, Wednesday 11 November: the year's grazing ends, and what you've begun by then decides the winter.";
// The column as it was: its overflow hidden, and its plaque always beside a portrait's slot.
const CLIPPED = '.ledger-col { overflow: hidden !important; }';
const BESIDE = '.ledger-col { grid-template-areas: "strip strip" "portrait plaque" "talk talk" "notes notes" !important; } .ledger-col > .portrait.empty { display: block !important; visibility: hidden !important; }';

function withNotes(state) {
  const [first] = state.ledger;
  const ledger = NAMES.map((name, i) => ({ ...first, visit: `${first.visit}_${i}`, villager: { ...first.villager, name, portrait: null },
    let_go: { promise_broken: true, ordinary_customer: false, ring: null, no_second_chance: null } }));
  return { ...state, ledger };
}
const withFeast = (state) => ({ ...state, feast: { id: 'martinmas', name: LONG_FEAST, hour: null } });

async function open(browser, screen, edit, plant) {
  const page = await browser.newPage({ viewport: SIZE, deviceScaleFactor: 1.5 });
  await stub(page, screen);
  await page.route('**/api/saves/1/state', (route) => route.fulfill({ json: edit(startState(screen)) }));
  await reach(page, screen);
  if (plant) { await page.addStyleTag({ content: plant }); await page.waitForTimeout(50); }
  return page;
}

/** How wide the plaque is against the column it sits in. */
function plaqueShare() {
  const col = document.querySelector('.ledger-col').getBoundingClientRect();
  return { share: document.querySelector('.plaque').getBoundingClientRect().width / col.width, cw: document.documentElement.clientWidth };
}

async function plaqueAt(browser, screen, plant) {
  const page = await open(browser, screen, withFeast, plant);
  const got = await page.evaluate(plaqueShare);
  await page.close();
  return got;
}

/** Wheels over the column to its end, then asks what is under the last note's Let it go. */
async function lastReachable(browser, plant) {
  const page = await open(browser, OWED, withNotes, plant);
  const col = await page.locator('.ledger-col').boundingBox();
  await page.mouse.move(col.x + col.width / 2, col.y + col.height / 2);
  await page.mouse.wheel(0, 2000);
  await page.waitForTimeout(150);
  const got = await page.evaluate(() => {
    const button = [...document.querySelectorAll('.ledger .note')].at(-1)?.querySelector('[data-action="let_it_go"]');
    if (button === undefined || button === null) return { problem: 'no Let it go on the last note' };
    const r = button.getBoundingClientRect();
    const col = document.querySelector('.ledger-col').getBoundingClientRect();
    const at = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
    if (r.bottom > col.bottom + 0.5 || r.top < col.top) return { problem: 'the last note\'s Let it go is outside the column' };
    if (at === null || !button.contains(at)) return { problem: 'the last note\'s Let it go is covered' };
    return { problem: null };
  });
  await page.close();
  return got.problem;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME });
let failed = false;
const plant = (name, caught) => { console.log(`plant "${name}": ${caught ? 'caught' : 'MISSED'}`); if (!caught) failed = true; };
const report = (label, ok, note = '') => { console.log(`${label}: ${ok ? 'ok' : 'FAILED'}${note}`); if (!ok) failed = true; };

const alone = await plaqueAt(browser, EMPTY);
const beside = await plaqueAt(browser, CUSTOMER);
report('no one at the counter, the plaque takes the column', alone.share > 0.9, ` (${alone.share.toFixed(2)} of its width)`);
report('a customer at the counter, the plaque stays beside the face', beside.share < 0.6, ` (${beside.share.toFixed(2)} of its width)`);
report(`laid out at ${SIZE.width}`, alone.cw === SIZE.width && beside.cw === SIZE.width);
const caught = await plaqueAt(browser, EMPTY, BESIDE);
plant('the plaque always beside the face\'s slot', caught.share <= 0.9);

const reached = await lastReachable(browser);
report('three owed notes, the last Let it go reachable by the wheel', reached === null, reached === null ? '' : ` (${reached})`);
const clipped = await lastReachable(browser, CLIPPED);
plant('the column clips', clipped !== null);
await browser.close();
process.exit(failed ? 1 : 0);
