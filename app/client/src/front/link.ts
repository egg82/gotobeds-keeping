// A transfer code as it is read aloud and as a link carries it. The server accepts a code typed with or without the
// gap, in any case (accounts/codes.py), so the page only has to show it and pass it on.

const JOIN = /^#join=([A-Za-z0-9-]{4,24})$/;

/** The code a link's fragment carries, or null when the page was not opened by a join link. */
export function codeFromHash(hash: string): string | null {
  return JOIN.exec(hash)?.[1] ?? null;
}

/** The link that opens the title on another device with the code filled in. */
export function joinLink(origin: string, code: string): string {
  return `${origin}/#join=${code}`;
}

/** The code as two groups of four, for the big display ("ABCD-EFGH" gives ["ABCD", "EFGH"]). */
export function groups(code: string): string[] {
  return code.split('-');
}

/** The code letter by letter, for a screen reader: "A, B, C, D, E, F, G, H". */
export function spelled(code: string): string {
  return [...code.replace('-', '')].join(', ');
}

/** "17:42": when a code stops working, as a clock time in the reader's own zone (never a countdown). */
export function until(endsAt: number, zone?: string): string {
  return new Date(endsAt).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: zone });
}
