// The week strip: seven cells from the API's `week`, today first. A day play lands on is `played`, a day that passes is
// `passes`; the labels are the village's names and "<first name> due". From captured API output (a week with a lapsing
// commission, Wednesday and Thursday passing).
import assert from 'node:assert/strict';
import type { StateView } from '../../../src/api';
import { counterFrom } from '../../../src/counter/facts';
import { plaque } from '../../../src/counter/scene';
import { drawStrip } from '../../../src/counter/time/strip';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../../dom';
import lapsing from '../fixtures/lapse/state_commission_lapsing.json';

const doc = asDoc(new FakeDocument());
const counter = counterFrom(lapsing as StateView);
const list = (week: typeof counter.week, cart: string | null) => asFake(asFake(drawStrip(doc, week, cart)).kids[0] as never);
const cells = list(counter.week, null).kids.map((k) => (typeof k === 'string' ? null : k)).filter((k) => k !== null);

assert.equal(cells.length, 7, 'seven days');
assert.deepEqual(cells.map((c) => c.className.split(' ').filter((x) => x !== 'day')),
  [['played', 'today'], ['played'], ['played'], ['played'], ['played'], ['passes'], ['passes']], 'today first; Wednesday and Thursday pass');
assert.deepEqual(cells.map((c) => c.dataset['day']), counter.week.map((d) => String(d.day.day)), 'a cell names its day by the API\'s number');
const said = (i: number) => cells[i]!.kids.map((k) => (typeof k === 'string' ? k : k.className + ':' + k.text));
assert.ok(said(0).includes('wd:Fri') && said(0).includes('what:Carter'), 'today carries the weekday and the village\'s name');
assert.ok(said(3).includes('due:Bryony due'), 'a deadline names the first name');
assert.equal(cells.flatMap((_, i) => said(i)).filter((t) => t.startsWith('due:')).length, 1, 'no ring falls due this week: the deadline is the only one');
const ringed = list(counter.week.map((d, i) => (i === 2 ? { ...d, rings: ['Ferry', 'Girl'] } : d)), null).kids.filter((k) => typeof k !== 'string');
assert.deepEqual(asFake(ringed[2] as never).kids.map((k) => (typeof k === 'string' ? k : k.className + ':' + k.text)).filter((t) => t.startsWith('due:')),
  ['due:Ferry due', 'due:Girl due'], 'a ring falling due shows as "<strip> due" on its day');
assert.ok(said(6).includes('what:Mr Cobb'), 'Mr Cobb shows on a day that passes');
assert.ok(said(5).includes('sr:passes by'), 'a passing day says so to a screen reader');
const todayPasses = asFake(drawStrip(doc, counter.week.map((d, i) => (i === 0 ? { ...d, played: false } : d)), null)).querySelector<FakeElement>('.sr');
assert.equal(todayPasses?.text, 'today, passes by', 'today and passing say both');
assert.ok(said(0).includes('sr:today'), 'today says so to a screen reader');

// The cart line sits under the strip as one paragraph, and is not drawn when the server sends none.
const withCart = asFake(drawStrip(doc, counter.week, 'Next cart, Friday: salt, spirits.')).kids.map((k) => (typeof k === 'string' ? k : k.className + ':' + k.text));
assert.deepEqual(withCart.slice(1), ['weekcart:Next cart, Friday: salt, spirits.']);
assert.equal(asFake(drawStrip(doc, counter.week, null)).kids.length, 1, 'no cart, no line');

// The line that sees Martinmas coming is the plaque's last, under the hours and the Assessor's news; the cart line stays
// under the strip. No line, nothing drawn.
const coming = 'Martinmas, Wednesday 11 November: the year\'s grazing ends.';
const plaqueLines = (c: typeof counter) => asFake(plaque(doc, c, false)).kids.map((k) => (typeof k === 'string' ? k : k.className + ':' + k.text));
assert.equal(plaqueLines({ ...counter, week_coming: coming }).at(-1), `law coming:${coming}`);
assert.ok(!plaqueLines({ ...counter, week_coming: null }).some((t) => t.startsWith('law coming')));
assert.equal(asFake(drawStrip(doc, counter.week, 'Next cart, Friday: salt, spirits.')).kids.length, 2, 'the strip draws only the cart line');

// The last day for work is named by its feast, and only on the day the API marks.
const martinmas = { id: 'martinmas', name: 'Martinmas', hour: null };
const marked = counter.week.map((d, i) => (i === 4 ? { ...d, last_day: true, day: { ...d.day, feast: martinmas } } : i === 5 ? { ...d, day: { ...d.day, feast: martinmas } } : d));
const markedCells = list(marked, null).kids.filter((k) => typeof k !== 'string').map((c) => asFake(c as never).kids.map((k) => (typeof k === 'string' ? k : k.className + ':' + k.text)));
assert.ok(markedCells[4]!.includes('what last:Martinmas'), 'the marked day names its feast');
assert.ok(!markedCells[5]!.some((t) => t.startsWith('what last')), 'a feast on a day not marked is not drawn');
assert.equal(markedCells.flat().filter((t) => t.startsWith('what last')).length, 1);

// A day holding a story event names its feast, then the event; a day with none names neither.
const lady = { id: 'lady_day', name: 'Lady Day', hour: null };
const wedding = counter.week.map((d, i) => (i === 2 ? { ...d, event: "Bryony's wedding", day: { ...d.day, feast: lady } } : { ...d, event: null }));
const weddingCells = list(wedding, null).kids.filter((k) => typeof k !== 'string').map((c) => asFake(c as never).kids.map((k) => (typeof k === 'string' ? k : k.className + ':' + k.text)));
assert.deepEqual(weddingCells[2]!.filter((t) => t.startsWith('what:')), ['what:Lady Day', "what:Bryony's wedding"]);
assert.equal(weddingCells.flat().filter((t) => t.includes('wedding')).length, 1, 'only the day holding it names it');

// The control: a week with no passing day draws none.
assert.equal(list(counter.week.map((d) => ({ ...d, played: true })), null).kids.filter((k) => typeof k !== 'string' && k.classList.contains('passes')).length, 0);

// The counter's plaque leaves the weekday to today's cell; the back room's keeps it.
assert.equal(asFake(plaque(doc, counter, false)).kids.filter((k) => typeof k !== 'string' && k.className === 'when').length, 0);
assert.equal(asFake(plaque(doc, counter)).kids.filter((k) => typeof k !== 'string' && k.className === 'when').length, 1);
