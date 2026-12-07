// The integer art scale: one art pixel is `u` CSS pixels, never fractional, so the pixel art stays crisp.
export interface Scale {
  u: number;
  /** The window's scale, larger than the rest because it is the room's one view outward. */
  wu: number;
  /** One third of `u`, for small props beside the room's big ones. */
  su: number;
  /** The window view's backdrop pixels per art pixel: enough that the 128 px backdrop covers the glass. */
  vk: number;
  /** Icons and the pixel frames around controls: one third of `u`, never under 2 so a frame line stays visible. */
  iu: number;
  /** The room's art (its wall, furniture and dressing), one scale for the whole view: the door about half the wall. */
  ru: number;
  layout: 'wide' | 'tall';
}

const SCENE_RATIO = 1.6;
const ART_PIXELS_ACROSS = { wide: 190, tall: 130 };
const WIDE_FROM = 700;
/** The share of a phone's width the window takes (its frame is 14 art pixels across), so a post and the figure read. */
const PHONE_WINDOW_SHARE = 0.32;
/** The wall's share of the room's height on a wide screen (counter.css's first row, as --wall-share). */
const WALL_SHARE = 0.34;
/** The wall's height in the room's art pixels, so the door (28 of them) is about half of it. */
const WALL_ART = 63;
/** A phone's strip across, in the room's art pixels. */
const PHONE_ROOM_ART = 78;

/** Sets the scale's custom properties and layout on a layer. */
export function applyScale(layer: HTMLElement, scale: Scale): void {
  layer.style.setProperty('--u', String(scale.u));
  layer.style.setProperty('--wu', String(scale.wu));
  layer.style.setProperty('--su', String(scale.su));
  layer.style.setProperty('--iu', String(scale.iu));
  layer.style.setProperty('--vk', String(scale.vk));
  layer.style.setProperty('--ru', String(scale.ru));
  layer.style.setProperty('--wall-share', String(WALL_SHARE));
  layer.dataset['layout'] = scale.layout;
}

export function scaleFor(width: number, height: number): Scale {
  const wide = width >= WIDE_FROM && width / height >= 1.1;
  const across = wide ? Math.min(width, Math.floor(height * SCENE_RATIO)) : width;
  const u = Math.max(1, Math.floor(across / ART_PIXELS_ACROSS[wide ? 'wide' : 'tall']));
  const su = Math.max(1, Math.floor(u / 3));
  const wu = wide ? Math.floor(u * 2.5) : Math.max(u * 2, Math.floor((width * PHONE_WINDOW_SHARE) / 14));
  const ru = Math.max(1, Math.floor(wide ? (Math.min(height, width / SCENE_RATIO) * WALL_SHARE) / WALL_ART : width / PHONE_ROOM_ART));
  return { u, wu, ru, vk: Math.max(1, Math.ceil((wu * 12) / 128)), su, iu: Math.max(2, su), layout: wide ? 'wide' : 'tall' };
}
