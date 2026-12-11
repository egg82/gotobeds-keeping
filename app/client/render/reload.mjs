// A reload on a screen that covers Menu comes back to the same screen as it was drawn (#546): every sheet, the back room
// and what lies over it, each working's surface and the opening's lines. Each case is reached by its taps, then changed
// the way a player leaves it (a page turned, jars swapped and one lifted, a plan pencilled and a charm in hand, a line
// read on), and must draw differently for that change; what is drawn is read, the page is reloaded and entered again by
// the door, and it must draw the same (render/reload-run.mjs). Walk-throughs and the ledger are render/reload-walk.mjs.
// The API is stubbed from captured fixtures and keeps the save's place as the server does (render/place-stub.mjs). The
// control serves the place without its screens, as before places held them, and must be caught; the first catch is
// enough. Usage: npm run build && node render/reload.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SCREENS } from './screens.mjs';
import { firstCaught, runAll } from './reload-run.mjs';

const tap = (action) => ({ do: 'tap', action });
const pencil = { do: 'pencil' };
// The payment prompt is a step inside the supplies sheet, not a place: a reload comes back to the sheet's cards.
const COVERING = SCREENS.filter((s) => !s.name.includes('walked through') && s.name !== 'supplies, paying'
  && s.steps.some((step) => step.do === 'tap' && step.action !== 'go_on'));
const CHANGES = {
  grimoire: [{ do: 'click', at: '[data-control="turn"]', last: true }],
  shelves: [{ do: 'click', at: '.jar' }, { do: 'click', at: '.jar', nth: 1 }, { do: 'click', at: '.jar', nth: 2 }],
  'mortar, asking who the tea is for': [{ do: 'click', at: '.for-whom input', last: true }],
  threading: [pencil, pencil, pencil], diagnosis: [pencil, pencil], bottle: [pencil, pencil], forgetting: [pencil], unthreading: [pencil, pencil],
};
const NIGHT = 'backroom/fixtures/night_at_wat';
const EXTRA = [
  ...['open_calendar', 'open_window', 'open_jars'].map((action) => ({ name: `back room, ${action}`, state: NIGHT, steps: [tap('to_back_room'), tap(action)], change: [] })),
  { name: 'back room, grimoire', state: NIGHT, steps: [tap('to_back_room'), tap('open_grimoire')], change: CHANGES.grimoire },
  { name: 'opening, signed and reading', raw: JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8')),
    result: 'opening/fixtures/named_result', steps: [], change: [{ do: 'sign' }, { do: 'line' }, { do: 'line' }], drafts: 0 },
];
const CASES = [...COVERING.map((s) => ({ ...s, change: CHANGES[s.name] ?? [] })), ...EXTRA]
  .filter((s) => process.env.ONLY === undefined || s.name.startsWith(process.env.ONLY));

const started = Date.now();
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = await runAll(browser, CASES, lines);
if (CASES.length < 20 && process.env.ONLY === undefined) { ok = false; lines.push(`only ${CASES.length} cases`); }
const caught = await firstCaught(browser, CASES, 'reading');
if (caught === null) ok = false;
lines.push(`control, a place without its screens: ${caught === null ? 'MISSED' : `caught at "${caught}"`}`);
await browser.close();
for (const line of lines) console.log(line);
console.log(`${CASES.length} cases in ${((Date.now() - started) / 1000).toFixed(1)} s`);
process.exit(ok ? 0 : 1);
