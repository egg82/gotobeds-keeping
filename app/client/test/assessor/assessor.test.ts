// What the plaque says about Cobb, from Assessor views the real API code produced (fixtures/capture.py), and the
// counter's line when the seal leaves a visit's night work no night.
import assert from 'node:assert/strict';
import type { AssessorView, StateView } from '../../src/api';
import { assessorLines, assessorTexts, bookAwayText, phoneShown, sealedText, signsText } from '../../src/counter/room/assessor';
import { choiceSpecs } from '../../src/counter/talk/choices';
import askJson from '../ask/fixtures/keep_gran_ask.json';
import climbingJson from './fixtures/climbing.json';
import sealedJson from './fixtures/sealed.json';
import warnedJson from './fixtures/warned.json';

const sealed = sealedJson as AssessorView;
assert.deepEqual(assessorTexts(sealed, 33), [
  'Back room sealed until Tue 10 Mar',
  'Recipe book away until Thu 12 Mar',
  "Cobb, Thu 12 Mar: seals the back room if Saturday's mark sticks",
], 'the most pressing three');
assert.deepEqual(assessorTexts({ ...sealed, sealed: null, book_back: null, next_visit: null }, 33), [], 'the signs are not the plaque\'s');
assert.equal(signsText(sealed), 'Cobb takes no tea · A child dared your step', 'the signs go beside the church door');
assert.equal(sealed.signs[0]?.line.spans.map((s) => s.text).join(''), 'Mr Cobb no longer takes a cup of tea when you offer one.');
assert.equal(signsText(climbingJson as AssessorView), null, 'no signs below his first stage');
assert.equal(signsText(null), null);

const warned = warnedJson as AssessorView;
const said = assessorTexts(warned, 31);
assert.deepEqual(said, ['Back room sealed Thu 5 Mar to Tue 10 Mar', 'Recipe book away until Thu 12 Mar',
  'Cobb, Thu 5 Mar: seals the back room'], 'a seal still to come says when it starts, and his next visit always shows');
assert.ok(assessorTexts({ ...warned, sealed: null }, 31).includes('Wat warned you: Cobb comes tomorrow at ten'));
assert.deepEqual(phoneShown(assessorLines(sealed, 33)), [true, false, true], 'a phone drops the book (the mortar says it), never the next visit');
assert.deepEqual(phoneShown(assessorLines({ ...sealed, next_visit: null }, 33)), [true, true]);
assert.ok(assessorTexts({ ...warned, sealed: null, book_back: null }, 31).includes('Cobb, Thu 5 Mar: seals the back room'),
  'a known visit says what it will do');

const climbing = climbingJson as AssessorView;
assert.deepEqual(assessorTexts(climbing, 12), [
  "Cobb, Thu 19 Feb: weighs your rare stock against the ledger if Saturday's mark sticks",
]);
assert.deepEqual(assessorTexts({ ...climbing, next_visit: null }, 12), [], 'nothing to say while nothing is coming');

const news = { ...sealed, last_visit: { ...sealed.last_visit!, news: true } };
assert.equal(assessorTexts({ ...news, sealed: null }, 33)[1], 'Cobb came Thu 5 Mar: he seals the back room',
  'a visit nobody saw lands on the plaque');

const until = sealed.sealed!.until;
assert.equal(sealedText(until), 'The back room is sealed until Tuesday 10 March. Nothing that needs a night can be taken on.');
const asking = (askJson as StateView).counter;
assert.ok(asking !== null && asking.kind === 'ask');
const ask = { ...asking, picks: [], sealed_until: until };
assert.deepEqual(choiceSpecs(ask).map((s) => s.command.kind), ['next'], 'an ask with every pick sealed out can still be let go');
assert.equal(bookAwayText(sealed), "The county has Ebba's recipe book until Thursday 12 March. Only what you know by heart can be made.");
assert.equal(bookAwayText(climbing), null);
