// What the opening's controls say. Labels are bare words; a refused name only shakes Sign (docs/decisions.md, "Every
// option works as worded, and none is offered twice").
export const OPENING = {
  sign: "GOTOBED'S", goIn: 'Go in', skip: 'Skip', name: 'Your name', pronouns: 'Spoken of as', signName: 'Sign',
  goOn: 'Go on', open: 'Open the shop',
  genders: { she: 'She', he: 'He', they: 'They' } as Record<string, string>,
} as const;
