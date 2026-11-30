// The integer art scale: one art pixel is `u` CSS pixels, never fractional, so the pixel art stays crisp.
export interface Scale {
  u: number;
  /** The window's scale, larger than the rest because it is the room's one view outward. */
  wu: number;
  /** One third of `u`, for small props beside the room's big ones. */
  su: number;
  layout: 'wide' | 'tall';
}

const SCENE_RATIO = 1.6;
const ART_PIXELS_ACROSS = { wide: 190, tall: 130 };
const WIDE_FROM = 700;

export function scaleFor(width: number, height: number): Scale {
  const wide = width >= WIDE_FROM && width / height >= 1.1;
  const across = wide ? Math.min(width, Math.floor(height * SCENE_RATIO)) : width;
  const u = Math.max(1, Math.floor(across / ART_PIXELS_ACROSS[wide ? 'wide' : 'tall']));
  return { u, wu: wide ? Math.floor(u * 2.5) : u * 2, su: Math.max(1, Math.floor(u / 3)), layout: wide ? 'wide' : 'tall' };
}
