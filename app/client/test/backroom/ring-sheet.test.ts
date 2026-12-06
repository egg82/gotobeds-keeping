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
  assert.deepEqual(layer.all().map((e) => e.dataset['action']).filter((a) => a !== undefined), ['not_yet', 'tie_again']);
  assert.equal(sent.length, 0, 'opening the screen pays nothing');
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
  assert.equal(spots(layer).length, table.charms.length);
  const marked = places(layer).filter((e) => /pencilled off/.test(e.attrs['aria-label'] ?? ''));
  const named = table.takes_off.map((id, i) => `${table.charms.find((c) => c.id === id)?.name}, pencilled off ${i + 1}`);
  assert.deepEqual(marked.map((e) => e.attrs['aria-label']), named, 'exactly the charms the command takes off are marked, in order');
  assert.deepEqual(layer.all().filter((e) => e.classList.contains('taken')).map((e) => e.text), table.takes_off.map((_, i) => `off ${i + 1}`),
    'each marked charm\'s caption is the taken one, which the sheet colours');
  assert.match(layer.querySelector<FakeElement>('.ring-card')?.text ?? '', /You'll sleep through tomorrow morning/);
  assert.equal(layer.querySelector<FakeElement>('.ring-line')?.text, "There's only the one way to take this cord down.");
  assert.equal(open({ ...screen, line: null }).layer.querySelector('.ring-line'), null, 'a screen with no line draws none');
  tap(layer, '[data-action="not_yet"]');
  assert.equal(sent.length, 0, 'Not yet pays nothing');
  assert.equal(stack.depth, 0, 'and closes the screen');
}
