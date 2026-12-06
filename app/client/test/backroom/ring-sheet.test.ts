// A ring's own screen: a renewal and a one-tap releasing open it, it shows the ring and the price card with one action,
// and "Not yet" holds the focus so nothing is paid by a stray Enter. The action is the sheet's only commit.
import assert from 'node:assert/strict';
import type { StateView, UnthreadingView } from '../../src/api';
import { backRoomFrom } from '../../src/backroom/facts';
import { releaseScreen, renewScreen, RingSheet, type RingScreen } from '../../src/backroom/ring-sheet';
import { StateStack } from '../../src/shell/stack';
import { FakeDocument, FakeElement, asDom, stubObserver, tap } from '../dom';
import kitJson from './fixtures/night_slack_kit.json';
import releaseJson from '../unthreading/fixtures/one_tap_night.json';
import cordJson from '../unthreading/fixtures/first.json';

const cord = cordJson as UnthreadingView;

stubObserver();

function open(screen: RingScreen): { sent: HTMLElement[]; stack: StateStack; layer: FakeElement } {
  const root = new FakeElement('main', new FakeDocument());
  const stack = new StateStack(asDom(root));
  const sent: HTMLElement[] = [];
  stack.push(new RingSheet(stack, screen, (control) => sent.push(control)));
  return { sent, stack, layer: root.kids[0] as FakeElement };
}

{
  const room = backRoomFrom(kitJson as StateView);
  const renew = room.rings.find((r) => r.ring === 'kit')?.renew;
  assert.ok(renew !== null && renew !== undefined);
  const screen = renewScreen(room, { ...renew }, cord);
  assert.equal(screen.ring?.ring, 'kit', 'the ring that is renewed is the one drawn');
  const { sent, layer } = open({ ...screen, ring: { ...screen.ring!, face: 'nan' } });
  assert.equal(layer.all().filter((e) => e.classList.contains('spot')).length, cord.charms.length, 'every charm is in its place');
  assert.equal(layer.all().filter((e) => e.classList.contains('place') && e.attrs['aria-disabled'] !== 'true').length, 0, 'and none of them acts');
  assert.ok(layer.all().some((e) => e.classList.contains('face')), 'the kept face is inside the ring');
  assert.match(layer.querySelector<FakeElement>('.ring-card')?.text ?? '', /−3 years/, 'the price card is in view');
  assert.equal(layer.querySelector<FakeElement>('.ring-sheet .keepings')?.querySelector('.renew') ?? null, null, 'the drawn ring offers no second renewal');
  assert.deepEqual(layer.all().filter((e) => e.attrs['data-action'] !== undefined || e.dataset['action'] !== undefined)
    .map((e) => e.dataset['action']).filter((a) => a !== undefined), ['not_yet', 'tie_again']);
  assert.equal(sent.length, 0, 'opening the screen pays nothing');
  tap(layer, '[data-action="tie_again"]');
  assert.equal(sent.length, 1, 'Tie it again sends the working');
}

{
  const view = releaseJson as StateView;
  const room = backRoomFrom(view);
  const work = room.releases[0]!;
  const screen = releaseScreen(room, work, cord);
  assert.equal(screen.action, 'unthread_sheet');
  assert.equal(screen.ring?.ring, work.ring);
  const { sent, stack, layer } = open(screen);
  assert.match(layer.querySelector<FakeElement>('.ring-card')?.text ?? '', /You'll sleep through tomorrow morning/);
  tap(layer, '[data-action="not_yet"]');
  assert.equal(sent.length, 0, 'Not yet pays nothing');
  assert.equal(stack.depth, 0, 'and closes the screen');
}
