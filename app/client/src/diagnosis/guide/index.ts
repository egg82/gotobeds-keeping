// The guided scripts, by case id. A guided visit whose case has no script is worked unguided.
import { BRYONY_GRAN_TIRED } from './bryony_gran_tired';
import type { Script } from './engine';

const SCRIPTS: Record<string, Script> = { bryony_gran_tired: BRYONY_GRAN_TIRED };

export function scriptFor(caseId: string): Script | null {
  return SCRIPTS[caseId] ?? null;
}
