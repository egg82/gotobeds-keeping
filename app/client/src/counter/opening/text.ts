// What the opening's controls say. Labels are bare words; a refused name shakes Sign and, when the server says what a
// name may hold, names it in one line (docs/decisions/principles.md, "Every option works as worded, and none is offered twice").
export const OPENING = {
  skip: 'Skip', name: 'Your name', pronouns: 'Spoken of as', signName: 'Sign',
  goOn: 'Go on', open: 'Open the shop',
  genders: { she: 'She', he: 'He', they: 'They' } as Record<string, string>,
} as const;

/** The line under a refused name; `allows` is the server's list of what may sit between letters, each a plural word. */
export function nameLine(allows: string[]): string {
  const last = allows.at(-1) ?? '';
  const marks = allows.length < 2 ? last : `${allows.slice(0, -1).join(', ')} or ${last}`;
  return `Use letters, with ${marks} between them.`;
}
