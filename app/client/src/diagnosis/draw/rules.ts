// The rules, on demand: closed until asked for, and absent from the guided first.
import { el } from '../../counter/dom';
import { traceRules } from '../../telemetry';

const RULES = [
  'Mark what you saw, Yes or No. Any condition that needs the other answer is crossed out.',
  '"Either" fits both answers, so it is never crossed out.',
  'Name a condition that is left standing, then give the remedy the grimoire lists for it.',
  'Marks are pencil and cost nothing. Giving the remedy is what counts.',
];

export function drawRules(doc: Document): HTMLElement {
  return traceRules(el(doc, 'details', 'dx-rules', el(doc, 'summary', 'obj', 'Rules'), el(doc, 'ul', '', ...RULES.map((r) => el(doc, 'li', '', r)))));
}
