// The live reading of a forgetting as the player pencils where to light, what to wet and which tie to cut, mirroring the
// server's rules (gotobeds_app/minigames/forget/rules.py) over the case's public table: fire spreads breadth-first from
// the lit herb, reed along every uncut tie, bog myrtle one way, and moss and the wetted herb never catch. It decides
// nothing: lighting is the `burn` command, and the server reads the plan again. Checked against readings the Python rules
// generate (test/forgetting/fixtures/readings.json).
import type { ForgettingView } from '../api';

export interface Plan {
  light: string | null;
  wet: string | null;
  cut: string | null;
}

export type Status = 'unlit' | 'smoulders' | 'spoiled' | 'short' | 'forgotten';
export type Verdict = 'done' | 'wish_kept' | 'wish_lost';

export interface Reading {
  /** Every herb that burns, in the order the fire reaches it. */
  burnt: string[];
  /** The herb that passed fire to each herb burnt but the lit one. */
  via: Record<string, string>;
  status: Status;
  verdict: Verdict | null;
}

type Herb = ForgettingView['herbs'][number];

function herbOf(table: ForgettingView, id: string): Herb | undefined {
  return table.herbs.find((h) => h.id === id);
}

function catches(table: ForgettingView, plan: Plan, id: string): boolean {
  return herbOf(table, id)?.kind !== 'moss' && id !== plan.wet;
}

function onward(table: ForgettingView, plan: Plan, id: string): string[] {
  const others = table.ties.filter((t) => t.id !== plan.cut && t.herbs.includes(id))
    .map((t) => (t.herbs[0] === id ? t.herbs[1] : t.herbs[0]) ?? '');
  const herb = herbOf(table, id);
  return herb?.kind === 'reed' ? others : others.filter((o) => o === herb?.passes_to);
}

function burn(table: ForgettingView, plan: Plan): Pick<Reading, 'burnt' | 'via'> {
  if (plan.light === null || !catches(table, plan, plan.light)) return { burnt: [], via: {} };
  const burnt = [plan.light];
  const via: Record<string, string> = {};
  const queue = [plan.light];
  for (let u = queue.shift(); u !== undefined; u = queue.shift()) {
    for (const v of onward(table, plan, u)) {
      const herb = herbOf(table, v);
      if (burnt.includes(v) || !catches(table, plan, v) || (herb?.kind === 'myrtle' && herb.catches_from !== u)) continue;
      burnt.push(v);
      via[v] = u;
      queue.push(v);
    }
  }
  return { burnt, via };
}

export function readingOf(table: ForgettingView, plan: Plan): Reading {
  const { burnt, via } = burn(table, plan);
  const at = (status: Status): Reading => ({ burnt, via, status, verdict: null });
  if (plan.light === null) return at('unlit');
  if (burnt.length === 0) return at('smoulders');
  if (table.spare.some((s) => burnt.includes(s))) return at('spoiled');
  if (!table.burn.every((b) => burnt.includes(b))) return at('short');
  const verdict: Verdict = table.wish === null ? 'done' : burnt.includes(table.wish) ? 'wish_lost' : 'wish_kept';
  return { burnt, via, status: 'forgotten', verdict };
}
