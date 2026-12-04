// Stand-ins for Web Audio and the browser, for the sound tests: node has neither.
export class Param {
  value = 1;
  /** The last ramp scheduled: [target, at]. */
  last: [number, number] | null = null;
  cancelScheduledValues(): void { this.last = null; }
  setValueAtTime(v: number): void { this.value = v; }
  linearRampToValueAtTime(v: number, at: number): void { this.last = [v, at]; }
  /** Where the param is heading: the last ramp's target, or its value if none is scheduled. */
  target(): number { return this.last === null ? this.value : this.last[0]; }
}
export class Node {
  gain = new Param();
  connected = true;
  out: unknown = null;
  connect(to: unknown): void { this.out = to; }
  disconnect(): void { this.connected = false; }
}
export class Source extends Node {
  buffer: { duration: number } | null = null;
  loop = false;
  loopStart = 0;
  loopEnd = 0;
  startedAt: [number, number] | null = null;
  stopped = false;
  onended: (() => void) | null = null;
  start(when = 0, offset = 0): void { this.startedAt = [when, offset]; }
  stop(): void { this.stopped = true; }
}
export class Ctx {
  currentTime = 100;
  destination = {};
  state = 'running';
  sources: Source[] = [];
  gains: Node[] = [];
  createGain(): Node { const g = new Node(); this.gains.push(g); return g; }
  createBufferSource(): Source { const s = new Source(); this.sources.push(s); return s; }
  decodeAudioData(bytes: ArrayBuffer): Promise<{ duration: number }> { return Promise.resolve({ duration: bytes.byteLength }); }
  resume(): Promise<void> { this.state = 'running'; return Promise.resolve(); }
  suspend(): Promise<void> { this.state = 'suspended'; return Promise.resolve(); }
}

/** What a source is heard at once its ramps are done: the product of every gain from it to the speakers. */
export function heardAt(source: Node): number {
  let g = 1;
  for (let n: unknown = source; n instanceof Node; n = n.out) g *= n.gain.target();
  return g;
}

/** A fetcher over files of the given lengths in seconds (the stand-in decoder makes a buffer of that many seconds). */
export function files(lengths: Record<string, number>, manifest: unknown, fetched: string[] = []) {
  return (url: string): Promise<ArrayBuffer | null> => {
    if (url === '/assets/manifest.json') return Promise.resolve(new TextEncoder().encode(JSON.stringify(manifest)).buffer as ArrayBuffer);
    fetched.push(url);
    const n = lengths[url];
    return Promise.resolve(n === undefined ? null : new ArrayBuffer(n));
  };
}

/** A `later` that holds its calls until the test runs them, as if each fade had finished. */
export function held(): { later: (fn: () => void) => void; run: () => void } {
  const due: (() => void)[] = [];
  return { later: (fn) => { due.push(fn); }, run: () => { for (const fn of due.splice(0)) fn(); } };
}

export const settle = () => new Promise((r) => setTimeout(r, 0));
