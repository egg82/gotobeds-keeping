// The live reading of a witch bottle as the player puts layers in, mirroring the server's rules
// (gotobeds_app/minigames/bottle/rules.py) over the case's public table: read from the bottom up, each layer acts on what
// the layer beneath it makes. It decides nothing: sealing is the `call_back` command, and the server reads the bottle
// again. Checked against readings the Python rules generate (test/bottle/fixtures/readings.json).
import type { BottleView } from '../api';

/** The item ids put in, bottom first. */
export type Plan = readonly string[];
export type Status = 'open' | 'answered';

/** What a layer calls: subject ids in case order, gentle or angry, and whether it reaches the fen. */
export interface Call {
  who: string[];
  gentle: boolean;
  far: boolean;
}

export interface Reading {
  /** What each layer calls, bottom first; null for nothing. */
  calls: (Call | null)[];
  /** Who the top layer brings, in case order. */
  comes: string[];
  gentle: boolean;
  status: Status;
}

type Item = BottleView['items'][number];

function layer(table: BottleView, item: Item, below: Call | null, under: Call | null): Call | null {
  if (item.kind === 'call') return { who: [...item.calls], gentle: false, far: below !== null && below.far };
  if (item.kind === 'block') return under;
  if (below === null || below.who.length === 0) return item.kind === 'reach' ? { who: [], gentle: false, far: true } : below;
  if (item.kind === 'narrow') return { who: [...item.calls], gentle: below.gentle, far: below.far };
  if (item.kind === 'turn_back') {
    const living = new Set(table.subjects.filter((s) => s.living).map((s) => s.id));
    return { who: below.who.filter((s) => !living.has(s)), gentle: below.gentle, far: below.far };
  }
  if (item.kind === 'gentle') return { who: below.who, gentle: true, far: below.far };
  return below;
}

export function readingOf(table: BottleView, plan: Plan): Reading {
  const calls: (Call | null)[] = [];
  plan.forEach((id, i) => {
    const item = table.items.find((x) => x.id === id);
    const below = i >= 1 ? calls[i - 1] ?? null : null;
    const under = i >= 2 ? calls[i - 2] ?? null : null;
    calls.push(item === undefined ? null : layer(table, item, below, under));
  });
  const top = calls.length > 0 ? calls[calls.length - 1] ?? null : null;
  const fen = new Set(table.subjects.filter((s) => s.fen).map((s) => s.id));
  const reached = new Set(top === null ? [] : top.who.filter((s) => top.far || !fen.has(s)));
  const comes = table.subjects.map((s) => s.id).filter((s) => reached.has(s));
  const gentle = top !== null && top.gentle;
  const goal = new Set(table.comes);
  const answered = comes.length > 0 && comes.length === goal.size && comes.every((s) => goal.has(s)) && gentle === table.gentle;
  return { calls, comes, gentle, status: answered ? 'answered' : 'open' };
}
