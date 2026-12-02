// A line's door cue is heard once as the slip shows it, however often the reading is redrawn; a portrait cue makes no sound.
import assert from 'node:assert/strict';
import { cueLine, CUE_EVENT } from '../../src/sound/cue';
import { FakeDocument } from '../dom';

const fake = new FakeDocument();
const heard: unknown[] = [];
fake.addEventListener(CUE_EVENT, (e) => heard.push((e as unknown as CustomEvent<string>).detail)); // the fake's listener type -- a real event arrives
const doc = fake as unknown as Document; // a stand-in document -- node has no DOM
const exit = { id: 'bryony_goes_owed' };
cueLine(doc, exit, 'door');
cueLine(doc, exit, 'door');
cueLine(doc, { id: 'bryony_yawns' }, 'yawn');
cueLine(doc, { id: 'plain' }, null);
assert.deepEqual(heard, ['door']);
