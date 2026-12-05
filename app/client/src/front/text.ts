// Every line the front screens say, in one place. Labels are bare words; a sentence appears only where something
// happened that the player should hear. A button that cannot act says nothing (docs/decisions/principles.md, "Every
// option works as worded, and none is offered twice").
export { DOWN_LINE } from '../counter/talk/play';

export const NAME = "Gotobed's Keeping";

export const LIMIT_LINE = 'Too many tries. Wait a while, then try again.';

export const TITLE = {
  begin: 'Open the shop', continue: 'Continue', saves: 'Saves', code: 'I have a code', device: 'Another device',
  settings: 'Settings', retry: 'Try again',
} as const;

export const SHEET = { back: 'Back' } as const;

export const SAVES = {
  heading: 'Saves', open: 'Open', remove: 'Remove', keep: 'Keep', add: 'New save', none: 'No saves.', jars: 'Jar shelf',
} as const;

export const DEVICE = {
  heading: 'Another device', codeHeading: "This shop's code", linkLabel: 'Link', copy: 'Copy link', copied: 'Copied',
  newCode: 'New code', ranOut: 'That code has run out.', enterHeading: 'Enter a code', enterLabel: 'Code', check: 'Check',
  join: 'Join', cancel: 'Cancel', badCode: "That code doesn't work. Check it, or ask for a new one.", mine: 'This is your shop already.',
} as const;

export const SETTINGS = {
  heading: 'Settings', credits: 'Credits', size: 'Text size', font: 'Font', motion: 'Motion', sound: 'Sound',
  volume: 'Overall volume', music: 'Music', room: 'Room sounds', effects: 'Effects',
  introduce: 'Introduce the shop',
  normal: 'Normal', large: 'Large', larger: 'Larger', pixel: 'Pixel', plain: 'Plain', on: 'On', off: 'Off',
} as const;

/** The live sample in settings: a real line from the counter, so a size is judged on what is read in play. */
export const SAMPLE = { who: 'Bryony Teale', line: 'Have you got something for Gran? She’s getting… sorry. She’s getting tired.' } as const;

export const CREDITS: readonly (readonly [string, string])[] = [
  ['Art', 'Time Fantasy, by finalbossblues'],
  ['Lettering', 'Pixelify Keeping, after Pixelify Sans by Stefie Justprince'],
  ['Plain letters', 'Atkinson Hyperlegible, by the Braille Institute'],
  ['Music', 'Cozy Medieval Folk, by Cheryl McC'],
  ['Music outside', 'Town & Village, by Joel Steudler'],
  ['Sounds', 'Sonniss GDC bundles, and freesound.org (CC0)'],
];

export const number = (n: number): string => `No. ${n}`;

export const removeAsk = (n: number): string => `Remove ${number(n)} for good?`;

export const goodUntil = (clock: string): string => `Good until ${clock}.`;

const saves = (n: number): string => `${n} ${n === 1 ? 'save' : 'saves'}`;

/** What a join would do, said once before it commits: what moves and what it joins. */
export function moves(here: number, there: number): string {
  if (here === 0) return there === 0 ? 'Join that shop.' : `Join that shop and its ${saves(there)}.`;
  if (there === 0) return `Your ${saves(here)} here move to that shop.`;
  return `Your ${saves(here)} here join${here === 1 ? 's' : ''} that shop's ${there}.`;
}

/** The cap refused the join: the counts are the browser's own, since the answer to a refused preview carries none. */
export function tooMany(here: number | null, max: number): string {
  return here === null || here === 0 ? `Those saves would come to more than ${max}.` : `Your ${saves(here)} and that shop's would come to more than ${max}.`;
}
