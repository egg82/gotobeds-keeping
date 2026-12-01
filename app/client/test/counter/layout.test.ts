import assert from 'node:assert/strict';
import { artUrl } from '../../src/counter/art';
import { leavesFor } from '../../src/counter/calendar';
import { counterFrom } from '../../src/counter/facts';
import { scaleFor } from '../../src/counter/scale';

for (const [w, h] of [[390, 844], [844, 390], [1440, 900], [1920, 1080], [3840, 2160], [320, 480], [300, 100]] as const) {
  const s = scaleFor(w, h);
  for (const n of [s.u, s.wu, s.su, s.iu, s.vk]) assert.ok(Number.isInteger(n) && n >= 1, `${w}x${h}: scale ${n} is a whole number`);
}
assert.equal(scaleFor(390, 844).layout, 'tall');
assert.equal(scaleFor(1440, 900).layout, 'wide');
assert.equal(scaleFor(844, 390).layout, 'wide');
assert.ok(scaleFor(3840, 2160).u > scaleFor(1440, 900).u, 'a bigger screen draws bigger art');

assert.equal(artUrl('faces', 'bryony'), '/assets/faces/bryony.png');

const state = counterFrom({
  save_id: 1, commands: 0, day: 0, month: 2, day_of_month: 2, weekday: 'monday', feast: null, village_names: [],
  moon: null, slot: 'morning', slot_closed: false, hours_left: 4, counter: null, ledger: [], stock: [], recipes: [],
});
assert.deepEqual(leavesFor(state).map((l) => l.kind), ['today', 'empty', 'empty'], 'no supply facts leave two empty leaves');
const withSupply = { ...state, supply: [{ weekday: 'Tuesday', items: ['salt'] }, { weekday: 'Wednesday', items: [] }, { weekday: 'Thursday', items: [] }] };
assert.deepEqual(leavesFor(withSupply).map((l) => l.kind), ['today', 'supply', 'supply'], 'only the two certain days are drawn');
assert.deepEqual(leavesFor(null).map((l) => l.kind), ['empty', 'empty', 'empty']);
