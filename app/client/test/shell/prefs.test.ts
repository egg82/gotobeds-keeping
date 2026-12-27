// Settings kept by the browser: only known choices survive a read, and motion the player never set follows the device.
import assert from 'node:assert/strict';
import { parseChosen, resolve } from '../../src/shell/prefs';

assert.deepEqual(parseChosen(null), {});
assert.deepEqual(parseChosen('not json'), {});
assert.deepEqual(parseChosen('[1,2]'), {});
assert.deepEqual(parseChosen('{"size":"larger","font":"comic","motion":"off","contrast":"high"}'), { size: 'larger', motion: 'off' });

assert.deepEqual(resolve({}, false), { size: 'normal', font: 'pixel', motion: 'on', sound: 'on', introduce: 'on', volume: 80, music: 100, room: 100, effects: 100 });
assert.equal(resolve({}, true).motion, 'off', 'a device asking for reduced motion starts with motion off');
assert.equal(resolve({ motion: 'on' }, true).motion, 'on', "the player's own choice outranks the device");
assert.equal(resolve({ size: 'large' }, true).size, 'large');
assert.equal(resolve({}, false, true).font, 'plain', 'a phone starts with the plain font');
assert.equal(resolve({ font: 'pixel' }, false, true).font, 'pixel', 'and keeps the pixel one when the player chose it');

assert.equal(resolve({}, false).sound, 'on', 'sound starts on');
assert.deepEqual(parseChosen('{"sound":"off","volume":"deafening"}'), { sound: 'off' });

// the old volume choices land on the slider positions that give today's levels (-14, -7 and 0 dB); medium was the default
assert.equal(resolve(parseChosen('{"volume":"quiet"}'), false).volume, 60);
assert.equal(resolve(parseChosen('{"volume":"medium"}'), false).volume, 80);
assert.equal(resolve(parseChosen('{"volume":"loud"}'), false).volume, 100);
assert.equal(resolve(parseChosen('{"volume":"quiet"}'), false).music, 100, 'the kinds start at full, so the old level is the overall alone');
assert.deepEqual(parseChosen('{"volume":35,"music":0,"room":100,"effects":12}'), { volume: 35, music: 0, room: 100, effects: 12 });
assert.deepEqual(parseChosen('{"volume":101,"music":-1,"room":2.5,"effects":"loud"}'), {}, 'only whole positions 0 to 100');
assert.equal(resolve({ music: 0 }, false).music, 0, 'a chosen 0 is kept, not read as unset');
