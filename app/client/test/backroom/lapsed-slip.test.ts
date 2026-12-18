// A lapsed calling's night slip (captured from the API: Wat's browband after its commission lapsed, still on the night's
// listing) offers letting it go as "Send <object> back to <name>", the object from the API's `subject`. The tap still opens
// the let-go confirm, whose button sends `let_it_go`; the everyday let-go keeps "Let <name> go without it".
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { labelOf } from '../../src/actions/vocabulary';
import { backRoomFrom } from '../../src/backroom/facts';
import { drawBackRoom, type RoomActions } from '../../src/backroom/scene';
import { counterFrom } from '../../src/counter/facts';
import { LetItGoSheet, type LetGoAsk } from '../../src/counter/time/let-it-go';
import type { StateStack } from '../../src/shell/stack';
import lapsedJson from '../bottle/fixtures/lapsed_night.json';
import { FakeDocument, FakeElement, asDoc, asDom, asFake, tap } from '../dom';

const lapsed = lapsedJson as StateView;
const [calling] = backRoomFrom(lapsed).callings;
assert.ok(calling !== undefined && calling.letGo !== null, 'the captured night lists a lapsed calling that stays, with its let-go');
assert.equal(calling.leftWithYou, "the mare's browband");

const asked: LetGoAsk[] = [];
const noop = (): void => {};
const actions: RoomActions = {
  openWork: noop, unthreadNow: noop, renew: noop, letItGo: (ask) => asked.push(ask), stayUp: noop, openCalendar: noop,
  openWindow: noop, openGrimoire: noop, openJars: noop, endSlot: noop, toCounter: noop, introduce: (_i, _l, then) => then(),
};
const drawn = asFake(drawBackRoom(asDoc(new FakeDocument()), counterFrom(lapsed), backRoomFrom(lapsed), [], actions));

const button = tap(drawn, '[data-action="let_it_go_slip"]');
assert.equal(button.text, "Send the mare's browband back to Wat");
assert.equal(drawn.querySelector<FakeElement>('[data-action="let_it_go"]'), null, 'the slip carries no everyday label');
assert.deepEqual(asked.map((a) => [a.visit, a.first]), [[calling.visit, 'Wat']], 'the tap opens the confirm for this calling');

const layer = new FakeDocument().createElement('div');
const sent: [string, unknown, number | undefined][] = [];
new LetItGoSheet({} as StateStack, asked[0]!, (kind, payload, _control, after) => { sent.push([kind, payload, after]); }, 7).enter(asDom(layer));
tap(layer, '[data-action="let_it_go_sheet"]');
assert.deepEqual(sent, [['let_it_go', { visit: calling.visit }, 7]], 'the confirm still sends let_it_go, against the log length it was drawn for');

assert.equal(labelOf('let_it_go', { who: 'Wat' }), 'Let Wat go without it', 'the everyday card keeps its label');
