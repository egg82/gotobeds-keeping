// A ring's own screen, from answers captured over the shipped content (counter/fixtures/capture.py): a renewal and a
// one-tap releasing open it, it shows the ring with every charm in its place, the kept face and a card of the price, and
// one action. A one-tap releasing's charms that come off are crossed and numbered. "Not yet" holds the focus, so nothing
// is paid by a stray Enter, and the action is the sheet's only commit.
import assert from 'node:assert/strict';
import type { StateView, UnthreadingView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { releaseScreen, renewScreen, RingSheet, type RingScreen } from '../../src/backroom/ring-sheet';
import { StateStack } from '../../src/shell/stack';
import { FakeDocument, FakeElement, asDom, stubObserver, tap } from '../dom';
import kitJson from './fixtures/night_slack_kit.json';
import kitCordJson from './fixtures/kit_cord.json';
import almsJson from './fixtures/night_alms_release.json';
import almsTableJson from './fixtures/alms_release_table.json';

stubObserver();

function open(screen: RingScreen): { sent: HTMLElement[]; stack: StateStack; layer: FakeElement } {
  const root = new FakeElement('main', new FakeDocument());
  const stack = new StateStack(asDom(root));
  const sent: HTMLElement[] = [];
  stack.push(new RingSheet(stack, screen, (control) => sent.push(control)));
  return { sent, stack, layer: root.kids[0] as FakeElement };
}

const spots = (layer: FakeElement): FakeElement[] => layer.all().filter((e) => e.classList.contains('spot'));
const places = (layer: FakeElement): FakeElement[] => layer.all().filter((e) => e.classList.contains('place'));

{
  const room = backRoomFrom(kitJson as StateView);
  const renew = room.rings.find((r) => r.ring === 'kit')?.renew;
  assert.ok(renew !== null && renew !== undefined);
  const cord = kitCordJson as UnthreadingView;
  const screen = renewScreen(room, renew, cord);
  assert.equal(screen.title, "Kit's keeping");
  const { sent, layer } = open({ ...screen, ring: { ...screen.ring!, face: 'nan' } });
  assert.equal(spots(layer).length, cord.charms.length, 'every charm is in its place');
  assert.equal(places(layer).filter((e) => /pencilled off/.test(e.attrs['aria-label'] ?? '')).length, 0, 'a renewal takes nothing off');
  assert.equal(places(layer).filter((e) => e.attrs['aria-disabled'] !== 'true').length, 0, 'and none of the charms acts');
  assert.ok(layer.all().some((e) => e.classList.contains('face')), 'the kept face is inside the ring');
  assert.match(layer.querySelector<FakeElement>('.ring-card')?.text ?? '', /−3 years/, 'the price card is in view');
  assert.equal(layer.querySelector<FakeElement>('.ring-line')?.text, "You'll tie the same knots again, in the same places.", 'the shop says why nothing is asked');
  assert.equal(screen.notes.at(-1), "If it gives way, Kit starts growing again.", 'a renewal says what comes back if the ring gives way');
  assert.match(layer.querySelector<FakeElement>('.ring-card')?.text ?? '', /If it gives way, Kit starts growing again\./, 'on the sheet\'s card');
  const held = renewScreen({ ...room, rings: room.rings.map((r) => ({ ...r, renew: r.renew === null ? null : { ...r.renew, givesWay: null } })) },
    { ...renew, givesWay: null }, cord);
  assert.ok(!held.notes.some((n) => /gives way, /.test(n)), 'a ring that holds says nothing of giving way');
  assert.deepEqual(layer.all().map((e) => e.dataset['action']).filter((a) => a !== undefined), ['not_yet', 'tie_again']);
  assert.equal(sent.length, 0, 'opening the screen pays nothing');
  assert.deepEqual(renewScreen(room, renew, cord).kept, { screen: 'ring_sheet', ring: 'kit' }, 'a renewal is kept by its ring');
  tap(layer, '[data-action="tie_again"]');
  assert.equal(sent.length, 1, 'Tie it again sends the working');
}

{
  const room = backRoomFrom(almsJson as StateView);
  const work = room.releases[0]!;
  const table = almsTableJson as UnthreadingView;
  assert.ok(work.oneTap && table.takes_off.length > 0);
  const screen = releaseScreen(room, work, table);
  assert.equal(screen.title, "The almswoman's keeping", "the title is the ring's name");
  assert.equal(screen.notes[0], `Wat Fenner · ${work.due}`, 'the note names the real patron');
  assert.equal(screen.action, 'unthread_sheet');
  const { sent, stack, layer } = open(screen);
  assert.deepEqual(screen.kept, { screen: 'ring_sheet', ring: work.ring, visit: work.visit }, 'a releasing is kept by its visit');
  assert.deepEqual(stack.screens(), [screen.kept], 'the stack keeps the sheet for the place');
  assert.equal(spots(layer).length, table.charms.length);
  assert.equal(screen.plain, true, 'a one-way releasing draws the ring as a plain picture');
  const has = (l: FakeElement, cls: string): number => l.all().filter((e) => e.classList.contains(cls)).length;
  const pictured = ['place', 'cap', 'nth', 'taken'].map((c) => has(layer, c));
  assert.deepEqual(pictured, [0, 0, 0, 0], 'no place is framed, captioned or numbered');
  assert.equal(has(layer, 'socket'), table.charms.length, 'every charm is still drawn');
  assert.equal(layer.all().filter((e) => e.classList.contains('socket') && e.classList.contains('off')).length, table.takes_off.length,
    'the charms the command takes off are still drawn crossed');
  const board = open({ ...screen, plain: false }).layer;
  assert.deepEqual(['place', 'cap', 'nth', 'taken'].map((c) => has(board, c)),
    [table.charms.length, table.charms.length, table.takes_off.length, table.takes_off.length],
    'planted control: the same cord drawn as a board has its places, captions and badges');
  assert.equal(releaseScreen(room, { ...work, oneTap: false }, table).plain, false, 'plain keys on the one-way field');
  assert.match(layer.querySelector<FakeElement>('.ring-card')?.text ?? '', /You'll sleep through tomorrow morning/);
  assert.doesNotMatch(layer.querySelector<FakeElement>('.ring-card')?.text ?? '', /gives way, /, 'a releasing is not giving way');
  assert.equal(layer.querySelector<FakeElement>('.ring-line')?.text, "There's only the one way to take this cord down.");
  assert.equal(open({ ...screen, line: null }).layer.querySelector('.ring-line'), null, 'a screen with no line draws none');
  tap(layer, '[data-action="not_yet"]');
  assert.equal(sent.length, 0, 'Not yet pays nothing');
  assert.equal(stack.depth, 0, 'and closes the screen');
}
