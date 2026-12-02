// The rules, on demand: closed until asked for, and absent from the guided first.
import { el } from '../../counter/dom';
import { traceRules } from '../../telemetry';

const RULES = [
  'Mark what you saw, Yes or No. A mark crosses out each condition that shows the other answer.',
  '"Either" fits both answers, so it never crosses a condition out.',
  'Name a condition that is left standing, then give the remedy the grimoire lists for it.',
  'Marks are pencil and cost nothing. Giving the remedy is what counts.',
];

export function drawRules(doc: Document): HTMLElement {
  return traceRules(el(doc, 'details', 'dx-rules', el(doc, 'summary', 'obj', 'Rules'), el(doc, 'ul', '', ...RULES.map((r) => el(doc, 'li', '', r)))));
}
