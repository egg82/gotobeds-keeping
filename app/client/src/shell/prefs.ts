// How this browser shows the game: text size, the pixel or plain font, motion and sound. Kept per browser, never per
// account (a phone and a desk want different sizes), and only the choices the player made: motion the player never set
// keeps following the device's reduced-motion setting, and the font starts plain on a phone and pixel elsewhere. Sound starts on (the owner's direction for the shop's sound).
// "Introduce the shop" is the save's own (the server reads it); this remembers the last choice, so a new save starts
// with it, and a returning player's next run starts with it off. Volume is four sliders (overall, then music, the
// room and effects under it), each a whole position 0 to 100; the old quiet, medium and loud choices read as the
// positions that give their levels.

export const CHOICES = {
  size: ['normal', 'large', 'larger'],
  font: ['pixel', 'plain'],
  motion: ['on', 'off'],
  sound: ['on', 'off'],
  introduce: ['on', 'off'],
} as const;

export type Setting = keyof typeof CHOICES;

/** The volume sliders: `volume` is the overall, the rest are kinds of sound (sound/mix.ts) that it scales. */
export const LEVELS = ['volume', 'music', 'room', 'effects'] as const;
export type Level = (typeof LEVELS)[number];
export const LEVEL_MAX = 100;

/** Where each slider starts: the overall at today's medium, every kind at full. */
export const LEVEL_START: Record<Level, number> = { volume: 80, music: LEVEL_MAX, room: LEVEL_MAX, effects: LEVEL_MAX };

/** The old overall volume choices as slider positions: 0.35 dB a step puts them at -14, -7 and 0 dB as before. */
const OLD_VOLUME: Record<string, number> = { quiet: 60, medium: 80, loud: 100 };

export type Prefs = { [K in Setting]: (typeof CHOICES)[K][number] } & Record<Level, number>;
export type Chosen = Partial<Prefs>;

/** What each text size multiplies the game's type by; the art keeps its whole-number scale. */
export const TEXT_SCALE: Record<Prefs['size'], number> = { normal: 1, large: 1.2, larger: 1.4 };

const KEY = 'gotobeds.prefs';
export const PREFS_EVENT = 'gotobeds:prefs';

/** The stored choices, keeping only fields whose value is one of that setting's choices. */
export function parseChosen(raw: string | null): Chosen {
  let data: unknown;
  try {
    data = JSON.parse(raw ?? '{}');
  } catch {
    return {};
  }
  if (typeof data !== 'object' || data === null) return {};
  const stored = data as Record<string, unknown>;
  const chosen: Record<string, string | number> = {};
  for (const setting of Object.keys(CHOICES) as Setting[]) {
    const value = stored[setting];
    if ((CHOICES[setting] as readonly unknown[]).includes(value)) chosen[setting] = value as string;
  }
  for (const level of LEVELS) {
    const value = level === 'volume' && typeof stored[level] === 'string' ? OLD_VOLUME[stored[level]] : stored[level];
    if (typeof value === 'number' && Number.isInteger(value) && value >= 0 && value <= LEVEL_MAX) chosen[level] = value;
  }
  return chosen as Chosen;
}

function definedLevels(chosen: Chosen): Partial<Record<Level, number>> {
  return Object.fromEntries(LEVELS.filter((l) => chosen[l] !== undefined).map((l) => [l, chosen[l]]));
}

/** The choices, and the start for each not made. `phone`: the plain font, since a new player could not read the pixel one there. */
export function resolve(chosen: Chosen, reducedMotion: boolean, phone = false): Prefs {
  return {
    size: chosen.size ?? 'normal', font: chosen.font ?? (phone ? 'plain' : 'pixel'), motion: chosen.motion ?? (reducedMotion ? 'off' : 'on'),
    sound: chosen.sound ?? 'on', introduce: chosen.introduce ?? 'on', ...LEVEL_START, ...definedLevels(chosen),
  };
}

function readChosen(): Chosen {
  try {
    return parseChosen(localStorage.getItem(KEY));
  } catch {
    return {}; // storage blocked: the defaults, for this visit
  }
}

function deviceStill(): boolean {
  return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/** A touch screen with a side as narrow as a phone's, held either way. */
function devicePhone(): boolean {
  return typeof matchMedia === 'function' && matchMedia('(pointer: coarse) and (max-width: 500px), (pointer: coarse) and (max-height: 500px)').matches;
}

export function currentPrefs(): Prefs {
  return resolve(readChosen(), deviceStill(), devicePhone());
}

/** Puts the prefs on the page root: `--ts` for type, `data-size`, `data-font` and `data-motion` for the CSS that keys on them. */
export function applyPrefs(root: HTMLElement, prefs: Prefs): void {
  root.style.setProperty('--ts', String(TEXT_SCALE[prefs.size]));
  root.dataset['size'] = prefs.size;
  root.dataset['font'] = prefs.font;
  root.dataset['motion'] = prefs.motion;
  root.ownerDocument.dispatchEvent(new Event(PREFS_EVENT));
}

/** Records one choice and applies the result at once. */
export function choose<K extends keyof Prefs>(root: HTMLElement, setting: K, value: Prefs[K]): Prefs {
  const chosen = { ...readChosen(), [setting]: value };
  try {
    localStorage.setItem(KEY, JSON.stringify(chosen));
  } catch {
    // storage blocked: the choice holds for this visit only
  }
  const prefs = resolve(chosen, deviceStill(), devicePhone());
  applyPrefs(root, prefs);
  return prefs;
}
