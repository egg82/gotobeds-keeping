// The releasing surface's rules and words, and the back room's slip for it, from answers captured off the real API over
// the shipped content (fixtures/capture.py): the night Maud's guided releasing is owed and the night Gran's one-tap
// releasing is, the hand-made table the rules are driven with, and the state after the first is released.
import assert from 'node:assert/strict';
import type { CommandResult, StateView, UnthreadingView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { allows, currentStep, isTarget, type Hand } from '../../src/unthreading/guide';
import { liveOf, readingOf, type Plan } from '../../src/unthreading/reading';
import { captionOf, goalOf, laterText, statusOf, subjectLines } from '../../src/unthreading/words';
import tableJson from './fixtures/first.json';
import nightJson from './fixtures/release_night.json';
import oneTapJson from './fixtures/one_tap_night.json';
import releasedJson from './fixtures/released.json';

const table = tableJson as UnthreadingView;
const night = nightJson as StateView;
const released = releasedJson as CommandResult;

function hand(plan: Plan, guided: boolean): Hand {
  return { plan, reading: readingOf(table, plan), hours: table.hours, live: liveOf(table), guided, locked: false,
    step: guided ? currentStep(table.guide, plan) : null };
}

// The slip names the morning slept through in the ruling's words, and who comes back later. Its words are the shipped
// case's, read from the night's listing; the one-tap night names who comes back.
const [slip] = backRoomFrom(night).releases;
const [work] = night.release_work;
assert.ok(slip !== undefined && work !== undefined);
assert.deepEqual([slip.kind, slip.ring, slip.visit, slip.release, slip.first, slip.workable, slip.oneTap, slip.line],
  ['release', work.ring, work.visit, work.release, true, work.workable, false, null]);
assert.equal(slip.title, night.wall.find((r) => r.ring === work.ring)?.name);
assert.equal(slip.who, night.ledger.find((e) => e.visit === work.visit)?.villager.name);
assert.deepEqual(slip.price.slice(0, 2), ['Takes the night', "You'll sleep through tomorrow morning"]);
assert.equal(slip.later, '', 'no one is due back in the afternoon');
const [tap] = backRoomFrom(oneTapJson as StateView).releases;
const [tapWork] = (oneTapJson as StateView).release_work;
assert.ok(tap !== undefined && tapWork !== undefined);
assert.deepEqual([tap.oneTap, tap.later], [true, `${tapWork.later.map((p) => p.name).join(', ')} comes back in the afternoon.`]);
assert.deepEqual(backRoomFrom(released.state).releases, [], 'released: the slip leaves the table');
assert.equal(released.state.costs.mornings_slept, 1);
assert.equal(backRoomFrom({ ...night, release_work: night.release_work.map((w) => ({ ...w, first: false })) }).releases[0]?.first, false,
  'the First plays only while no releasing with a surface is done');

// Guided: only the lead comes off, then only the commit; nothing else acts.
const start = hand([], true);
assert.equal(currentStep(table.guide, []), table.guide[0]);
assert.ok(allows(start, { kind: 'take', charm: 'lead' }) && isTarget(start, { kind: 'take', charm: 'lead' }));
assert.ok(!allows(start, { kind: 'take', charm: 'thread' }) && !allows(start, { kind: 'commit' }));
const taken = hand(['lead'], true);
assert.ok(allows(taken, { kind: 'commit' }) && !allows(taken, { kind: 'undo' }) && !allows(taken, { kind: 'take', charm: 'grass' }));

// Unguided: any charm comes off until the hours are spent or the reading settles; Undo needs something taken.
const free = hand([], false);
assert.ok(allows(free, { kind: 'take', charm: 'thread' }) && !allows(free, { kind: 'undo' }) && !allows(free, { kind: 'commit' }));
const spent = hand(['lead'], false);
assert.ok(!allows(spent, { kind: 'take', charm: 'thread' }) && allows(spent, { kind: 'undo' }) && allows(spent, { kind: 'commit' }));
// A plan that does not release is greyed, not left to shake: Unthread it waits for the reading to say so.
const spoils = hand(['thread'], false);
assert.ok(allows(spoils, { kind: 'undo' }) && !allows(spoils, { kind: 'commit' }), 'a plan that spoils the keeping');
assert.ok(allows({ ...spoils, plan: ['lead'], reading: readingOf(table, ['lead']) }, { kind: 'commit' }));
assert.ok(!allows({ ...free, locked: true }, { kind: 'take', charm: 'lead' }));

// The words: captions read the closed-up cord, the subjects stand against the goal, the status says what unthreading does.
const r = readingOf(table, ['lead']);
assert.deepEqual(table.charms.map((_, i) => captionOf(table, ['lead'], r, i)),
  ['names the harvest supper', 'holds the harvest supper', 'roots nothing', 'off 1', 'frees the harvest supper']);
assert.equal(captionOf(table, [], readingOf(table, []), 3), 'quiets beside it');
assert.equal(goalOf(table), 'Free the harvest supper.');
assert.deepEqual(subjectLines(table, r), [{ id: 'supper', name: 'The harvest supper', aim: 'free', now: 'freed', fine: true, before: false }]);
assert.equal(subjectLines(table, readingOf(table, ['thread']))[0]?.fine, false);
// A subject an earlier releasing freed shows as freed before, and met.
const settled = { ...table, settled: ['supper'] };
assert.equal(statusOf({ ...readingOf(table, []), fates: { supper: 'freed' } }), 'Not all of it is freed yet.');
assert.equal(statusOf(readingOf(table, [])), 'Nothing is freed yet.');
assert.deepEqual(subjectLines(settled, readingOf(settled, []))[0], { id: 'supper', name: 'The harvest supper', aim: 'free', now: 'freed', fine: true, before: true });
// A subject's name is shown as authored mid-line, so a name stays a name.
const named = { ...table, subjects: [{ id: 'supper', name: 'Maud' }] };
assert.equal(captionOf(named, ['lead'], r, 0), 'names Maud');
assert.equal(goalOf(named), 'Free Maud.');
assert.equal(statusOf(r), 'Unthreading this plan releases it.');
assert.equal(laterText([]), '');
assert.equal(laterText(['Wat Fenner', 'Nan Teale', 'Abner Thew']), 'Wat Fenner, Nan Teale and Abner Thew come back in the afternoon.');

// Another visit's charm can't come off and says so; a charm gone earlier is gone.
const visits = { ...table, inert: ['grass'], gone: ['thread'] };
const other: Hand = { ...hand([], false), live: liveOf(visits) };
assert.ok(!allows(other, { kind: 'take', charm: 'grass' }) && !allows(other, { kind: 'take', charm: 'thread' }));
assert.ok(allows(other, { kind: 'take', charm: 'lead' }));
assert.equal(captionOf(visits, [], readingOf(visits, []), 2), 'not tonight');
assert.equal(captionOf(visits, [], readingOf(visits, []), 0), 'gone');
