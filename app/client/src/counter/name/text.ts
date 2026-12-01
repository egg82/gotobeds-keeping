// What the naming step says. Labels are bare words; a refused name only shakes Begin (docs/decisions.md, "Every option
// works as worded, and none is offered twice").
export const NAME = {
  heading: 'Your name', label: 'Your name', pronouns: 'Spoken of as', begin: 'Begin',
  genders: { she: 'She', he: 'He', they: 'They' } as Record<string, string>,
} as const;
