import assert from 'node:assert/strict';
import { artUrl } from '../../src/counter/art';
import { scaleFor } from '../../src/counter/scale';

for (const [w, h] of [[390, 844], [844, 390], [1440, 900], [1920, 1080], [3840, 2160], [320, 480], [300, 100]] as const) {
  const s = scaleFor(w, h);
  for (const n of [s.u, s.wu, s.su, s.iu, s.vk]) assert.ok(Number.isInteger(n) && n >= 1, `${w}x${h}: scale ${n} is a whole number`);
}
assert.equal(scaleFor(390, 844).layout, 'tall');
for (const w of [360, 390]) assert.ok(scaleFor(w, 800).wu * 14 >= 100, `${w} wide: the phone's window is at least 100 px across`);
assert.equal(scaleFor(1440, 900).layout, 'wide');
assert.equal(scaleFor(844, 390).layout, 'wide');
assert.ok(scaleFor(3840, 2160).u > scaleFor(1440, 900).u, 'a bigger screen draws bigger art');

assert.equal(artUrl('faces', 'bryony'), '/assets/faces/bryony.png');

