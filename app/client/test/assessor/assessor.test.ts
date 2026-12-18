// What the plaque says about Cobb, from Assessor views the real API code produced (fixtures/capture.py), and the
// counter's line when the seal leaves a visit's night work no night.
import assert from 'node:assert/strict';
import type { AssessorView, StateView } from '../../src/api';
import { assessorLines, assessorTexts, bookAwayText, inWords, nextChalkText, phoneShown, sealedText, signsText } from '../../src/counter/room/assessor';
import { choiceSpecs } from '../../src/counter/talk/choices';
import askJson from '../ask/fixtures/keep_gran_ask.json';
import climbingJson from './fixtures/climbing.json';
import countedJson from './fixtures/counted.json';
import sealedJson from './fixtures/sealed.json';
import warnedJson from './fixtures/warned.json';

const sealed = sealedJson as AssessorView;
assert.deepEqual(assessorTexts(sealed, 33), [
  'Back room sealed until Tue 10 Mar',
  'Recipe book away until Thu 12 Mar',
  "Mr Cobb, Thu 12 Mar: seals the back room if Saturday's mark sticks",
], 'the most pressing three');
assert.deepEqual(assessorTexts({ ...sealed, sealed: null, book_back: null, next_visit: null }, 33), [], 'the signs are not the plaque\'s');
assert.equal(signsText(sealed), "Mr Cobb turns down the cup before it's offered · A child touched your step on a dare", 'the signs go beside the church door');
assert.equal(sealed.signs[0]?.line.spans.map((s) => s.text).join(''), "Mr Cobb says no to the cup before you've lifted the pot.");
assert.equal(signsText(climbingJson as AssessorView), null, 'no signs below his first stage');
assert.equal(signsText(null), null);

const warned = warnedJson as AssessorView;
const said = assessorTexts(warned, 31);
assert.deepEqual(said, ['Back room sealed Thu 5 Mar to Tue 10 Mar', 'Recipe book away until Thu 12 Mar',
  'Mr Cobb, Thu 5 Mar: seals the back room'], 'a seal still to come says when it starts, and his next visit always shows');
assert.ok(assessorTexts({ ...warned, sealed: null }, 30).includes('Wat warned you: Mr Cobb comes Thu 5 Mar at ten'));
assert.deepEqual(phoneShown(assessorLines(sealed, 33)), [true, false, true], 'a phone drops the book (the mortar says it), never the next visit');
assert.deepEqual(phoneShown(assessorLines({ ...sealed, next_visit: null }, 33)), [true, true]);
assert.equal(nextChalkText(warned), 'Thu: back room sealed', 'a known visit folds into the chalk line as its weekday and stage');
assert.equal(nextChalkText(sealed), null, 'a visit that hangs on Saturday\'s mark is not folded');
assert.equal(nextChalkText({ ...warned, next_visit: null }), null);
assert.equal(nextChalkText(null), null);
assert.deepEqual(phoneShown(assessorLines(warned, 31), true), [true, false, false], 'a folded next visit is not drawn twice on a phone');
assert.deepEqual(phoneShown(assessorLines(warned, 31)), [true, false, true], 'unfolded, it is never the line that goes');
assert.ok(assessorTexts({ ...warned, sealed: null, book_back: null }, 31).includes('Mr Cobb, Thu 5 Mar: seals the back room'),
  'a known visit says what it will do');

const climbing = climbingJson as AssessorView;
assert.deepEqual(assessorTexts(climbing, 12), [
  "Mr Cobb, Thu 19 Feb: weighs your rare stock against the ledger if Saturday's mark sticks",
]);
assert.deepEqual(assessorTexts({ ...climbing, next_visit: null }, 12), [], 'nothing to say while nothing is coming');
assert.deepEqual(assessorTexts({ ...climbing, unmet_name: 'The inspector' }, 12), [
  "The inspector, Thu 19 Feb: weighs your rare stock against the ledger if Saturday's mark sticks",
], 'until the shopkeeper has met him, the plaque does not name him');
assert.ok(assessorTexts({ ...warned, sealed: null, unmet_name: 'The inspector' }, 30).includes('Wat warned you: The inspector comes Thu 5 Mar at ten'));

const news = { ...sealed, last_visit: { ...sealed.last_visit!, news: true } };
assert.equal(assessorTexts({ ...news, sealed: null }, 33)[1], 'Thu 5 Mar: Mr Cobb seals the back room',
  'a visit nobody saw lands on the plaque');

const until = sealed.sealed!.until;
assert.equal(sealedText(until), 'The back room is sealed until Tuesday 10 March. Nothing that needs a night can be taken on.');
const asking = (askJson as StateView).counter;
assert.ok(asking !== null && asking.kind === 'ask');
const ask = { ...asking, picks: [], sealed_until: until };
assert.deepEqual(choiceSpecs(ask).map((s) => s.command.kind), ['next', 'decline'], 'an ask with every pick sealed out can still be let go or turned down');
assert.equal(bookAwayText(sealed), "The county has Ebba's recipe book until Thursday 12 March. Only what you know by heart can be made.");
assert.equal(bookAwayText(climbing), null);
assert.equal(bookAwayText(sealed, true), 'The county has the recipe book until Thursday 12 March. Only what you know by heart can be made.',
  'once the shopkeeper has forgotten Ebba the book is not named as hers');

const counted = countedJson as AssessorView;
assert.ok(assessorTexts(counted, 81).includes('Mr Cobb counted the Saltcote children: forty, where it has always been forty-one'),
  'with Nan dead the count is said as a change, on his own day');
const kept = { ...counted, count: { ...counted.count!, children: 41 } };
assert.ok(assessorTexts(kept, 81).includes('Mr Cobb counted the Saltcote children: forty-one, as it has always been'));
assert.ok(assessorTexts({ ...counted, count: { ...counted.count!, news: true } }, 89)
  .includes('Mr Cobb counted the Saltcote children: forty, where it has always been forty-one'),
  'counted on a day nobody plays, it is news on the first played day after');
assert.ok(!assessorTexts(counted, 90).some((t) => t.includes('Saltcote')), 'after the day it is first seen the plaque moves on');
assert.deepEqual([inWords(40), inWords(41), inWords(42), inWords(13), inWords(0)], ['forty', 'forty-one', 'forty-two', 'thirteen', 'none']);
