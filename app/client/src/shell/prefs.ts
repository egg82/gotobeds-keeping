// How this browser shows the game: text size, the pixel or plain font, motion and sound. Kept per browser, never per
// account (a phone and a desk want different sizes), and only the choices the player made: motion the player never set
// keeps following the device's reduced-motion setting. Sound starts on (the owner's direction for the shop's sound).
// "Introduce the shop" is the save's own (the server reads it); this remembers the last choice, so a new save starts
// with it, and a returning player's next run starts with it off.

export const CHOICES = {
  size: ['normal', 'large', 'larger'],
  font: ['pixel', 'plain'],
  motion: ['on', 'off'],
  sound: ['on', 'off'],
  volume: ['quiet', 'medium', 'loud'],
  introduce: ['on', 'off'],
} as const;

export type Setting = keyof typeof CHOICES;
export type Prefs = { [K in Setting]: (typeof CHOICES)[K][number] };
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
  const chosen: Record<string, string> = {};
  for (const setting of Object.keys(CHOICES) as Setting[]) {
    const value = (data as Record<string, unknown>)[setting];
    if ((CHOICES[setting] as readonly unknown[]).includes(value)) chosen[setting] = value as string;
  }
  return chosen as Chosen;
}

export function resolve(chosen: Chosen, reducedMotion: boolean): Prefs {
  return {
    size: chosen.size ?? 'normal', font: chosen.font ?? 'pixel', motion: chosen.motion ?? (reducedMotion ? 'off' : 'on'),
    sound: chosen.sound ?? 'on', volume: chosen.volume ?? 'medium', introduce: chosen.introduce ?? 'on',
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

export function currentPrefs(): Prefs {
  return resolve(readChosen(), deviceStill());
}

/** Puts the prefs on the page root: `--ts` for type, `data-font` and `data-motion` for the CSS that keys on them. */
export function applyPrefs(root: HTMLElement, prefs: Prefs): void {
  root.style.setProperty('--ts', String(TEXT_SCALE[prefs.size]));
  root.dataset['font'] = prefs.font;
  root.dataset['motion'] = prefs.motion;
  root.ownerDocument.dispatchEvent(new Event(PREFS_EVENT));
}

/** Records one choice and applies the result at once. */
export function choose<K extends Setting>(root: HTMLElement, setting: K, value: Prefs[K]): Prefs {
  const chosen = { ...readChosen(), [setting]: value };
  try {
    localStorage.setItem(KEY, JSON.stringify(chosen));
  } catch {
    // storage blocked: the choice holds for this visit only
  }
  const prefs = resolve(chosen, deviceStill());
  applyPrefs(root, prefs);
  return prefs;
}
