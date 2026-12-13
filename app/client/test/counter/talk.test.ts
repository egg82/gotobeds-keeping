// The slip's reading, from real API output (test/counter/fixtures: captured from the running api, not written by hand).
import assert from 'node:assert/strict';
import type { CommandResult, StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { cueClass } from '../../src/counter/portrait';
import { atEnd, cueOf, pagerOf, personOf, pointsOf, talkFor, type Item } from '../../src/counter/talk/talk';
import bryonyState from './fixtures/bryony_state.json';
import servedTonic from './fixtures/served_tonic.json';
import walkScene from './fixtures/walk_scene.json';
import handedOver from '../make/fixtures/handed_over.json';
import wilfAfterNext from './fixtures/wilf_after_next.json';
import madeTea from '../make/fixtures/made_tea.json';
import teaLabel from '../make/fixtures/tea_label.json';

const bryony = counterFrom(bryonyState as StateView);
const talk = talkFor(bryony.visit, []);
assert.deepEqual(talk.items.map((i) => i.line.id), bryony.visit?.lines.map((l) => l.id), 'a visit with no reply reads its own lines');
assert.ok(talk.items.length >= 2, 'Bryony has several lines to read one at a time');
assert.equal(atEnd(talk, 0), false);
assert.equal(atEnd(talk, talk.items.length - 1), true, 'choices come up on the last line');

const byId = (id: string): Item => talk.items.find((i) => i.line.id === id) as Item;
assert.deepEqual(talk.items.slice(0, 2).map((i) => i.line.id), ['bryony_arrives', 'bryony_greets'], 'she comes in and greets you first');
assert.equal(cueOf((talk.items[0] as Item).line), 'door', 'the bell rings as she comes in');
const first = byId('bryony_asks_for_gran');
assert.equal(personOf(first)?.portrait, 'bryony');
assert.equal(cueOf(first.line), null);
const yawn = byId('bryony_yawns');
assert.equal(yawn.line.speaker.kind, 'shop', 'the yawn is a beat in the shop voice');
assert.equal(cueOf(yawn.line), 'yawn', 'the yawn beat carries the cue');
assert.equal(personOf(yawn)?.portrait, 'bryony', 'a shop line keeps her portrait, so the cue plays on it');
const linked = first.line.spans.filter((s) => pointsOf(s) !== null);
assert.ok(linked.length === 1 && linked.every((s) => s.points_at.length > 0), 'linked spans are the ones with points_at');
assert.deepEqual(first.line.spans.filter((s) => pointsOf(s) === null).every((s) => s.points_at.length === 0), true);
assert.equal(pointsOf({ text: 'tired', points_at: [], cue: null }), null, 'the words alone link nothing');
assert.equal(pointsOf({ text: 'x', points_at: [{ kind: 'feature', id: 'a' }, { kind: 'condition', id: 'b' }], cue: null }), 'feature:a condition:b');
const second = byId('bryony_asks_again');
assert.equal(cueOf(second.line), null);

assert.equal(cueClass('yawn'), 'cue-yawn');
assert.equal(cueClass('levitate'), null, 'a cue the page has no beat for shows nothing');
assert.equal(cueClass(null), null);

// A visitor with no portrait on file is drawn as an empty box, never another person's face: Wilf's fixture with his
// portrait taken off.
const noPortrait = structuredClone((wilfAfterNext as CommandResult).state);
for (const w of noPortrait.counter?.who ?? []) w.portrait = null;
const wilf = counterFrom(noPortrait);
const wilfTalk = talkFor(wilf.visit, []);
assert.equal(personOf(wilfTalk.items[0] as Item)?.portrait ?? null, null);
assert.equal(personOf(wilfTalk.items[0] as Item)?.name, 'Wilf Saberton');

// A reply from the visitor who just left is read first, drawn with that visitor, and ends before the next beat's lines.
const served = servedTonic as CommandResult;
const people = [...(bryony.visit?.who ?? [])];
const replies = served.said.map((line): Item => ({ line, people }));
const afterServe = talkFor(counterFrom(served.state).visit, replies);
assert.equal(afterServe.items.length, replies.length + (counterFrom(served.state).visit?.lines.length ?? 0));
assert.equal(afterServe.items[0]?.line.id, 'bryony_takes_tonic');
assert.equal(personOf(afterServe.items[0] as Item)?.id, 'bryony');
const handed = handedOver as CommandResult;  // Bryony's call-back: Go on sees her take the tea and go
const handReplies = handed.said.map((line): Item => ({ line, people }));
assert.deepEqual(handed.said.map((l) => l.id), ['bryony_takes_sleep_tea', 'bryony_goes_served'], 'what it meant to her, then her exit');
const afterHand = talkFor(counterFrom(handed.state).visit, handReplies);
assert.deepEqual(afterHand.items.slice(0, 2).map((i) => i.line.id), handed.said.map((l) => l.id), 'her reply is read first');

// A shop line keeps the beat's first person; a villager's own line is drawn with that villager.
const walk = counterFrom(walkScene as StateView);
const walkTalk = talkFor(walk.visit, []);
const narration = walkTalk.items.find((i) => i.line.speaker.kind === 'shop') as Item;
assert.equal(personOf(narration)?.id, walk.visit?.who[0]?.id);
const spoken = walkTalk.items.find((i) => i.line.speaker.kind === 'villager') as Item;
assert.equal(personOf(spoken)?.id, spoken.line.speaker.id);
assert.equal(talkFor(null, []).items.length, 0, 'an empty counter has nothing to read');


// A winter passage's pager is its own: the composed line and the passage lines, then the ending's scenes as a pager
// beginning again, split by the lines' `winter` field.
const winterLine = (id: string, winter: boolean): Item => ({ line: { ...(talk.items[0] as Item).line, id, winter: winter ? true : null }, people: [] });
const run = { items: [winterLine('c', true), winterLine('p1', true), winterLine('p2', true), winterLine('s1', false), winterLine('s2', false), winterLine('s3', false)] };
assert.deepEqual(pagerOf(run, 0), { at: 0, total: 3 }, 'the passage pager counts the passage alone');
assert.deepEqual(pagerOf(run, 2), { at: 2, total: 3 });
assert.deepEqual(pagerOf(run, 3), { at: 0, total: 3 }, 'the first scene line starts a pager of its own');
assert.deepEqual(pagerOf(run, 5), { at: 2, total: 3 });
assert.deepEqual(pagerOf(talk, 1), { at: 1, total: talk.items.length }, 'with no winter line one pager runs the whole talk');
