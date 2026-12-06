// Putting a shelf in order: page state only, since moving a jar spends nothing and the server never hears of it. Each
// jar carries its mark, the place Ebba's pencil line says it belongs at; the line's pieces meet across two jars side by
// side when their marks follow on, and run unbroken across the shelf once every jar stands at its mark.
import type { JarView } from '../../api';

/** The jars with the ones at places `a` and `b` swapped. */
export function swap(jars: readonly JarView[], a: number, b: number): JarView[] {
  const out = [...jars];
  const [x, y] = [out[a], out[b]];
  if (x === undefined || y === undefined) return out;
  out[a] = y;
  out[b] = x;
  return out;
}

/** Every jar stands at its mark. */
export function inOrder(jars: readonly JarView[]): boolean {
  return jars.every((j, i) => j.mark === i);
}

/** The line's pieces on two jars side by side meet: the second's mark follows the first's. */
export function meets(left: JarView, right: JarView): boolean {
  return right.mark === left.mark + 1;
}

/** The line falls across the shelf from the top of the first label to the bottom of the last: where it crosses a
 * label with this mark, as heights from the label's top in percent, at its left and right edges. */
export function stroke(mark: number, count: number): { from: number; to: number } {
  const top = 52;
  const drop = 40;
  return { from: top + (drop * mark) / count, to: top + (drop * (mark + 1)) / count };
}

/** The jars in the order last left this page session, else as the shelf is found. */
export function arranged(found: readonly JarView[], kept: readonly string[] | undefined): JarView[] {
  if (kept === undefined || kept.length !== found.length) return [...found];
  const byId = new Map(found.map((j) => [j.id, j]));
  const out = kept.map((id) => byId.get(id));
  return out.every((j): j is JarView => j !== undefined) ? out : [...found];
}
