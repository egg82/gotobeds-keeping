// Settings kept by the browser: only known choices survive a read, and motion the player never set follows the device.
import assert from 'node:assert/strict';
import { parseChosen, resolve } from '../../src/shell/prefs';

assert.deepEqual(parseChosen(null), {});
assert.deepEqual(parseChosen('not json'), {});
assert.deepEqual(parseChosen('[1,2]'), {});
assert.deepEqual(parseChosen('{"size":"larger","font":"comic","motion":"off","contrast":"high"}'), { size: 'larger', motion: 'off' });

assert.deepEqual(resolve({}, false), { size: 'normal', font: 'pixel', motion: 'on', sound: 'on', volume: 'medium', introduce: 'on' });
assert.equal(resolve({}, true).motion, 'off', 'a device asking for reduced motion starts with motion off');
assert.equal(resolve({ motion: 'on' }, true).motion, 'on', "the player's own choice outranks the device");
assert.equal(resolve({ size: 'large' }, true).size, 'large');

assert.equal(resolve({}, false).sound, 'on', 'sound starts on');
assert.equal(resolve({}, false).volume, 'medium');
assert.deepEqual(parseChosen('{"sound":"off","volume":"deafening"}'), { sound: 'off' });
