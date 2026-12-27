// The back room's slip for a releasing, from answers captured off the real API over the shipped content
// (fixtures/capture.py): the nights Maud's guided releasing and Gran's one-tap one are owed, and the state after the first.
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { laterText } from '../../src/unthreading/words';
import nightJson from './fixtures/release_night.json';
import oneTapJson from './fixtures/one_tap_night.json';
import releasedJson from './fixtures/released.json';

const night = nightJson as StateView;
const released = releasedJson as CommandResult;

// The slip names the morning slept through in the ruling's words, and who comes back later. Its words are the shipped
// case's, read from the night's listing; the one-tap night names who comes back.
const [slip] = backRoomFrom(night).releases;
const [work] = night.release_work;
assert.ok(slip !== undefined && work !== undefined);
assert.deepEqual([slip.kind, slip.ring, slip.visit, slip.release, slip.first, slip.workable, slip.oneTap, slip.line],
  ['release', work.ring, work.visit, work.release, true, work.workable, false, null]);
assert.deepEqual([slip.button, slip.title], [work.button, work.title]);
assert.equal(slip.who, night.ledger.find((e) => e.visit === work.visit)?.villager.name);
assert.deepEqual(slip.price.slice(0, 2), ['Takes the night', "You'll sleep through tomorrow morning"]);
assert.equal(slip.later, '', 'no one is due back in the afternoon');
const [tap] = backRoomFrom(oneTapJson as StateView).releases;
const [tapWork] = (oneTapJson as StateView).release_work;
assert.ok(tap !== undefined && tapWork !== undefined);
assert.deepEqual([tap.oneTap, tap.later], [true, laterText(tapWork.later.map((p) => p.name))]);
assert.deepEqual(backRoomFrom(released.state).releases, [], 'released: the slip leaves the table');
assert.equal(released.state.costs.mornings_slept, 1);
assert.equal(backRoomFrom({ ...night, release_work: night.release_work.map((w) => ({ ...w, first: false })) }).releases[0]?.first, false,
  'the First plays only while no releasing has shown its board');
