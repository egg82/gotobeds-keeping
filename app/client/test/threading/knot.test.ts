// A daylight knot is drawn as a thread with tied knots, not the keeping's cord circle and round sockets: the thread
// takes the case's own colour, a place holds a knot with the charm's icon, and the keeping's drawing is as it was.
import assert from 'node:assert/strict';
import type { ThreadingView } from '../../src/api';
import { StateStack } from '../../src/shell/stack';
import { ThreadingState, type Job } from '../../src/threading/state';
import { captionUp, HEIGHT, pointOf, stretchPath, threadPath, WIDTH } from '../../src/threading/draw/knot';
import { FakeDocument, FakeElement, asDom, stubObserver, tap } from '../dom';
import kitJson from './fixtures/kit_keeping.json';

stubObserver();
const job: Job = { tie: { kind: 'daylight', visit: 'wilf_knot' }, threading: 'kit_keeping', title: 'A knotted thread', who: 'Wilf', due: '', price: [], sidePrice: null, first: true };
const kit = { ...(kitJson as ThreadingView), guide: [] };

function layerOf(table: ThreadingView): FakeElement {
  const doc = new FakeDocument();
  const root = new FakeElement('main', doc);
  const stack = new StateStack(asDom(root));
  stack.push(new ThreadingState(stack, { saveId: 7, commands: 3, job, table }, () => undefined));
  return root.kids[0] as FakeElement;
}
const has = (layer: FakeElement, sel: string): boolean => layer.querySelector(sel) !== null;
/** An SVG node drawn with `class`: the fake document matches selectors on `className` alone. */
const svg = (layer: FakeElement, cls: string): boolean => layer.all().some((e) => e.attrs['class'] === cls);

{
  const layer = layerOf({ ...kit, everyday: true, thread: '#524d46' });
  const ring = layer.querySelector<FakeElement>('.th-knot');
  assert.ok(ring !== null, 'a knot draws the thread');
  assert.equal(ring.style.props['--thread'], '#524d46', "the case's thread colour reaches the page");
  assert.ok(svg(layer, 'thread') && !has(layer, '.cord-art') && !has(layer, '.sk'), 'no cord circle, no round socket');
  assert.equal(layer.querySelectorAll('.knot-bare').length, 4, 'four bare places on a cold thread');
  for (const [charm, at] of [['tooth', 0], ['bit', 1]] as const) {
    tap(layer, `[data-key="charm-${charm}"]`);
    tap(layer, `[data-key="place-${at}"]`);
  }
  assert.equal(layer.querySelectorAll('.knot-held').length, 2, 'a charm sits in a tied knot');
  assert.ok(has(layer, '.knot-held') && svg(layer, 'knot-tie') && has(layer, '.charm-icon'));
}
{
  // Tie off is greyed while a place is empty and the foot says why, on a knot as on a keeping; a full ring has no such line.
  const knot = { ...kit, everyday: true, goal_line: 'Tie it to the post.' };
  const layer = layerOf(knot);
  assert.equal(layer.querySelector<FakeElement>('.th-goal')?.text, 'Tie it to the post.', 'the authored goal line is drawn');
  assert.equal(layer.querySelector<FakeElement>('.missing')?.text, 'Fill all 4 places to tie off. 4 are empty.');
  for (const [charm, at] of [['tooth', 0], ['bit', 1], ['grass', 2]] as const) {
    tap(layer, `[data-key="charm-${charm}"]`);
    tap(layer, `[data-key="place-${at}"]`);
  }
  assert.equal(layer.querySelector<FakeElement>('.missing')?.text, 'Fill all 4 places to tie off. 1 is empty.');
  assert.equal(layer.querySelector<FakeElement>('.th-reading'), null, 'no reading is said while a place is empty');
  tap(layer, '[data-key="charm-feather"]');
  tap(layer, '[data-key="place-3"]');
  assert.equal(layer.querySelector<FakeElement>('.missing'), null, 'a full knot has no line');
}
{
  // The root is drawn in the picture: a root beside the name binds the stretch between them, and the open thread puts
  // nothing beyond its ends, so fen grass at the far end binds nothing. No words say which tie it is.
  const tie = (ring: readonly string[]): FakeElement => {
    const layer = layerOf({ ...kit, everyday: true });
    ring.forEach((charm, at) => {
      tap(layer, `[data-key="charm-${charm}"]`);
      tap(layer, `[data-key="place-${at}"]`);
    });
    return layer;
  };
  const bound = (layer: FakeElement): string[] => layer.all().filter((e) => e.attrs['class'] === 'knot-root').map((e) => e.attrs['d'] ?? '');
  const rooted = tie(['tooth', 'grass', 'bit', 'feather']);
  assert.equal(bound(rooted).length, 1, 'a rooted tie draws one binding');
  assert.deepEqual(bound(rooted), [stretchPath(0, 4, 'kit_keeping')], 'the root binds the stretch from the name to it');
  assert.ok(threadPath(4, 'kit_keeping').includes(stretchPath(0, 4, 'kit_keeping').slice(stretchPath(0, 4, 'kit_keeping').indexOf('Q'))), 'over the thread as drawn');
  const loose = tie(['tooth', 'bit', 'feather', 'grass']);
  assert.deepEqual(bound(loose), [], 'a root at the far end binds nothing');
  for (const layer of [rooted, loose]) assert.equal(layer.querySelector<FakeElement>('.th-reading'), null, 'no verdict and no status line');
}
{
  const layer = layerOf({ ...kit, everyday: true, thread: null });
  assert.equal(layer.querySelector<FakeElement>('.th-knot')?.style.props['--thread'], undefined, 'no colour set: the page default');
}
{
  const layer = layerOf(kit);
  assert.ok(has(layer, '.cord-art') && has(layer, '.sk') && !has(layer, '.th-knot'), "the keeping's cord is the cut art");
}
{
  const d = threadPath(5, 'wilf_warts');
  assert.equal((d.match(/Q/g) ?? []).length, 5 + 1, 'one slack stretch between each pair of places, and one to each loose end');
  assert.notEqual(threadPath(4, 'wilf_sprain'), threadPath(5, 'wilf_warts'));
  assert.equal(threadPath(5, 'wilf_warts'), d, 'the same case draws the same sags every time');
  assert.notEqual(threadPath(5, 'hob_sprain'), d, 'another case sags otherwise');
  for (let n = 3; n <= 7; n++) {
    const pts = [...threadPath(n, 'wilf_sprain').matchAll(/[MQ]?(-?[\d.]+) (-?[\d.]+)/g)].map((m) => [Number(m[1]), Number(m[2])] as const);
    const places = Array.from({ length: n }, (_, i) => pointOf(i, n, 'wilf_sprain'));
    for (let i = 1; i < n; i++) assert.ok(places[i]![0] > places[i - 1]![0], `${n} places: place ${i} is right of place ${i - 1}, in order along one line`);
    const [head, tail] = [pts[0]!, pts[pts.length - 1]!];
    assert.ok(head[0] < places[0]![0] && head[1] > places[0]![1], `${n} places: a loose end trails down past the first place`);
    assert.ok(tail[0] > places[n - 1]![0] && tail[1] > places[n - 1]![1], `${n} places: a loose end trails down past the last place`);
    assert.ok(Math.hypot(head[0] - tail[0], head[1] - tail[1]) > WIDTH / 2, `${n} places: the two loose ends hang apart, the thread does not close`);
    for (let i = 0; i <= n; i++) {
      const [a, c, b] = [pts[i * 2]!, pts[i * 2 + 1]!, pts[i * 2 + 2]!];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      assert.ok(c[1] - (a[1] + b[1]) / 2 >= 0.1 * len, `${n} places: stretch ${i} dips well below its chord, as a hanging thread sags between knots`);
    }
    for (const [x, y] of places) assert.ok(x > 0 && x < WIDTH && y > 0 && y < HEIGHT, `${n} places: every place is inside the box`);
  }
  assert.deepEqual([0, 1, 2, 3].map((i) => captionUp(i, 4)), [true, false, true, true], 'the end places keep their captions above the loose ends');
  assert.deepEqual([0, 1, 2, 3, 4].map((i) => captionUp(i, 5)), [true, false, true, false, true]);
}
