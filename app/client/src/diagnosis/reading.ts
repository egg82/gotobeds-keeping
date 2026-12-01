// The diagnosis plan and its live reading, computed on the page from the case's public table. The reading is the same
// rule as the Python `reading` (gotobeds_app/minigames/diagnosis/rules.py): a mark rules out each condition that shows
// the other answer for that feature; `either` agrees with anything and an unmarked feature rules nothing out. The
// server judges a commit; this only draws what the pencil marks leave standing.
import type { CaseView } from '../api';

export type Mark = 'yes' | 'no';

/** What is pencilled in so far: marks by feature id, and the chosen condition and remedy. Free to change until committed. */
export interface Plan {
  readonly marks: Readonly<Record<string, Mark>>;
  readonly condition: string | null;
  readonly remedy: string | null;
}

export const EMPTY_PLAN: Plan = { marks: {}, condition: null, remedy: null };

/** The plan with `feature` marked; marking it the same again clears it. */
export function pencil(plan: Plan, feature: string, mark: Mark): Plan {
  const marks = { ...plan.marks };
  if (marks[feature] === mark) delete marks[feature];
  else marks[feature] = mark;
  return { ...plan, marks };
}

/** The plan naming `condition`; naming it again puts it back. */
export function pickCondition(plan: Plan, condition: string): Plan {
  return { ...plan, condition: plan.condition === condition ? null : condition };
}

/** The plan giving `remedy`; choosing it again puts it back. */
export function pickRemedy(plan: Plan, remedy: string): Plan {
  return { ...plan, remedy: plan.remedy === remedy ? null : remedy };
}

/** `ruledOut[condition id]` lists the feature ids whose mark disagrees with it (only conditions with a clash appear). */
export interface Reading {
  ruledOut: Record<string, string[]>;
  surviving: string[];
}

export function readingOf(table: CaseView, marks: Readonly<Record<string, Mark>>): Reading {
  const ruledOut: Record<string, string[]> = {};
  for (const condition of table.conditions) {
    const clashes = table.features.map((f) => f.id).filter((id) => {
      const mark = marks[id];
      return mark !== undefined && condition.has[id] !== 'either' && condition.has[id] !== mark;
    });
    if (clashes.length > 0) ruledOut[condition.id] = clashes;
  }
  return { ruledOut, surviving: table.conditions.map((c) => c.id).filter((id) => ruledOut[id] === undefined) };
}

/** True when the plan has both a condition and a remedy, so there is something to commit. */
export function complete(plan: Plan): boolean {
  return plan.condition !== null && plan.remedy !== null;
}
