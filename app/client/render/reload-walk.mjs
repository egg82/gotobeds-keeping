// A reload during a walk-through, or with a name typed in the ledger, comes back to the same (#546). Each working's and
// the diagnosis's guided First is walked through to its end, the page reloaded and entered again by the door, and the
// walk-through must draw the same: the place keeps which walk-through is open and the server serves the save as it
// stood before the commit (render/place-stub.mjs plays that part). A name typed in the ledger and not yet signed is in
// this browser's storage, and comes back. Controls, each caught at its first case: a walk-through served without what
// it is drawn from falls back to where its Back leads; storage that refuses gives an empty field and no error.
// Usage: npm run build && node render/reload-walk.mjs
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SCREENS } from './screens.mjs';
import { firstCaught, reloads, runAll } from './reload-run.mjs';

const WALKS = SCREENS.filter((s) => s.name.includes('walked through')).map((s) => ({ ...s, change: [] }));
const LEDGER = { name: 'opening, a name typed in the ledger', raw: JSON.parse(readFileSync('test/counter/fixtures/bryony_state.json', 'utf8')),
  result: 'opening/fixtures/named_result', steps: [], change: [{ do: 'type' }], drafts: 1 };

const started = Date.now();
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const lines = [];
let ok = await runAll(browser, [...WALKS, LEDGER], lines);
if (WALKS.length < 4) { ok = false; lines.push(`only ${WALKS.length} walk-throughs`); }
const caught = await firstCaught(browser, WALKS, 'no-walk');
if (caught === null) ok = false;
lines.push(`control, a walk-through with nothing to draw it from: ${caught === null ? 'MISSED' : `caught at "${caught}"`}`);
const r = await reloads(browser, LEDGER, 'all', true).catch((e) => String(e.message));
const fine = typeof r !== 'string' && !r.same && r.errors.length === 0;
if (!fine) ok = false;
lines.push(`control, storage that refuses: ${fine ? 'an empty field, no error' : typeof r === 'string' ? `error ${r}` : r.same ? 'MISSED' : r.errors.join('; ')}`);
await browser.close();
for (const line of lines) console.log(line);
console.log(`${WALKS.length + 1} cases in ${((Date.now() - started) / 1000).toFixed(1)} s`);
process.exit(ok ? 0 : 1);
