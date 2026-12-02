// What a figure or a price shows, and what it says aloud, as one string each, for tests that pin both.
import { partsSay, type Figure, type Part } from '../src/counter/figure';

export function shown(parts: Part | Part[]): string {
  const one = (p: Part): string => (typeof p === 'string' ? p : p.label === null ? p.text : `${p.label} ${p.text}`);
  return (Array.isArray(parts) ? parts : [parts]).map(one).join(' · ');
}

export function said(parts: Part | Part[]): string {
  return partsSay(Array.isArray(parts) ? parts : [parts]);
}

export type { Figure };
