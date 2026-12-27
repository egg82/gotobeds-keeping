// The End sheet's lines for promises due today, keyed on the API's `due_today` and `due_today_all`.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import type { EndSlotPreviewView } from '../../../src/api';
import { letGoLines } from '../../../src/counter/time/letgo';

const quiet = JSON.parse(readFileSync('test/counter/fixtures/end_slot_preview_afternoon.json', 'utf8')) as EndSlotPreviewView;
const SLOT = { id: 'morning', label: 'Morning', closed: false, hoursLeft: 3 } as Parameters<typeof letGoLines>[1];
const amos = { visit: 'a', villager: { id: 'amos', name: 'Amos Rook', called: 'Amos', portrait: null },
  remedy: { id: 'camphor_ointment', name: 'Camphor ointment' }, how: 'make' as const } satisfies EndSlotPreviewView['due_today'][number];
const added = (due_today: EndSlotPreviewView['due_today'], due_today_all: boolean): number =>
  letGoLines({ ...quiet, due_today, due_today_all }, SLOT).length - letGoLines({ ...quiet, due_today: [], due_today_all: true }, SLOT).length;

test('each promise due today adds its line, and one more says when they cannot all be kept', () => {
  assert.equal(added([amos], true), 1);
  assert.equal(added([amos, { ...amos, visit: 'b' }], true), 2);
  assert.equal(added([amos, { ...amos, visit: 'b' }], false), 3);
});
