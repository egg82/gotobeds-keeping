// Ending a slot passes its unseen beats by; the sheet says so once for the whole slot, built from each beat's cast, never
// once per beat.
import assert from 'node:assert/strict';
import type { AheadView, EndSlotPreviewView, StateView } from '../../../src/api';
import { counterFrom } from '../../../src/counter/facts';
import { letGoLines } from '../../../src/counter/time/letgo';
import { shown } from '../../figures';
import bryonyState from '../fixtures/bryony_state.json';
import endMorning from '../fixtures/end_slot_preview_morning.json';

const morning = endMorning as EndSlotPreviewView;
const inMorning = { ...counterFrom(bryonyState as StateView).slot, id: 'morning', label: 'Morning' };
const inNight = { ...inMorning, id: 'night', label: 'Night' };
const lines = (ahead: AheadView[], slot = inMorning, over: Partial<EndSlotPreviewView> = {}) =>
  letGoLines({ ...morning, ahead, ...over }, slot).map(shown).filter((l) => l.includes('more to'));
const unseen = (...who: string[]): AheadView => ({ beat: 'a_scene', kind: 'scene', effect: 'unseen', due: null, takes: [],
  who: who.map((name) => ({ id: name.toLowerCase(), name, called: name.split(' ')[0]!, portrait: name.toLowerCase() })) });
const tail = ' Ending now passes it by.';

// The day-1 capture holds two unseen beats with nobody in them: one line.
assert.equal(morning.ahead.filter((b) => b.effect === 'unseen').length, 2);
assert.deepEqual(lines(morning.ahead), [`There's more to this morning in the shop.${tail}`]);
assert.ok(!letGoLines(morning, inMorning).map(shown).some((l) => l.includes('goes unread')), 'no per-beat sentence is left');

// The three forms.
assert.deepEqual(lines([unseen('Hob Cole')]), [`There's more to this morning with Hob.${tail}`]);
assert.deepEqual(lines([unseen()]), [`There's more to this morning in the shop.${tail}`]);
assert.deepEqual(lines([unseen('Hob Cole'), unseen()]), [`There's more to this morning, with Hob, and something in the shop.${tail}`]);

// First names, once each, in queue order, joined as a list.
assert.deepEqual(lines([unseen('Hob Cole'), unseen('Ivy Marsh')]), [`There's more to this morning with Hob and Ivy.${tail}`]);
assert.deepEqual(lines([unseen('Ivy Marsh'), unseen('Hob Cole'), unseen('Ivy Marsh'), unseen('Amos Rook')]),
  [`There's more to this morning with Ivy, Hob and Amos.${tail}`]);
assert.deepEqual(lines([unseen('Hob Cole'), unseen('Ivy Marsh'), unseen('Amos Rook'), unseen()]),
  [`There's more to this morning, with Hob, Ivy and Amos, and something in the shop.${tail}`]);

// A villager named on a visitor line is not repeated unless a beat of their own is unseen.
const hob = { ...morning.ahead[2]!, who: [{ id: 'hob', name: 'Hob Cole', called: 'Hob', portrait: 'hob' }] };
assert.deepEqual(lines([hob, unseen()]), [`There's more to this morning in the shop.${tail}`]);
assert.deepEqual(lines([hob, unseen('Hob Cole')]), [`There's more to this morning with Hob.${tail}`]);
const order = letGoLines({ ...morning, ahead: [hob, unseen()], cart: { spans: [{ text: 'The cart is in.' }] } as never }, inMorning).map(shown);
assert.deepEqual(order.slice(0, 3), ['Hob Cole leaves unserved.', `There's more to this morning in the shop.${tail}`, 'The cart is in.'],
  'after the visitor lines, before the cart line');

// Nothing unseen, no line.
assert.deepEqual(lines([hob]), []);

// A night reads "tonight".
assert.deepEqual(lines([unseen('Hob Cole')], inNight), [`There's more to tonight with Hob.${tail}`]);
assert.deepEqual(lines([unseen('Hob Cole'), unseen()], inNight), [`There's more to tonight, with Hob, and something in the shop.${tail}`]);
assert.deepEqual(lines([unseen()], { ...inMorning, id: 'afternoon', label: 'Afternoon' }), [`There's more to this afternoon in the shop.${tail}`]);
