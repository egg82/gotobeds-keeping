// A daylight knot is drawn as a thread with tied knots, not the keeping's cord circle and round sockets: the thread
// takes the case's own colour, a place holds a knot with the charm's icon, and the keeping's drawing is as it was.
import assert from 'node:assert/strict';
import type { ThreadingView } from '../../src/api';
import { StateStack } from '../../src/shell/stack';
import { ThreadingState, type Job } from '../../src/threading/state';
import { threadPath } from '../../src/threading/draw/knot';
import { FakeDocument, FakeElement, asDom, stubObserver, tap } from '../dom';
import kitJson from './fixtures/kit_keeping.json';

stubObserver();
const job: Job = { tie: { kind: 'daylight', visit: 'wilf_knot' }, threading: 'kit_keeping', title: 'A knotted thread', who: 'Wilf', due: '', price: [] };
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
    for (let i = 0; i <= n; i++) {
      const [a, c, b] = [pts[i * 2], pts[i * 2 + 1], pts[i * 2 + 2]];
      assert.ok(a !== undefined && c !== undefined && b !== undefined);
      const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] as const;
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const off = Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / len;
      assert.ok(off > 0.1 * len, `${n} places: stretch ${i} is a curve, not a straight line (${off.toFixed(1)} off a ${len.toFixed(1)} chord)`);
      assert.ok((c[0] - mid[0]) * (mid[0] - 75) + (c[1] - mid[1]) * (mid[1] - 75) > 0, `${n} places: stretch ${i} bows away from the middle`);
    }
    const [head, tail] = [pts[0], pts[pts.length - 1]];
    assert.ok(head !== undefined && tail !== undefined);
    assert.ok(Math.hypot(head[0] - tail[0], head[1] - tail[1]) > 10, `${n} places: the two loose ends hang apart, the thread does not close`);
  }
}
