// The page's sound through Web Audio: a master gain (the overall volume), a gain per kind of sound under it (music, the
// room, effects) and a gain per loop under its kind, over buffers fetched
// from the assets volume the first time each is wanted. Buffers, not media elements, because the music's full and
// thinned mixes must stay sample-locked to fade across, and a buffer loops without a gap. Each loop plays the region
// the cut set's manifest names (tools/assets/audio.py says why the files are padded). Without the volume a fetch
// fails and that loop stays silent, as a missing sprite leaves an empty box.
import { FADE_S, gainOf, KIND, KINDS, LOOPS, type Kind, type Loop, type OneShot } from './mix';

export type FetchBytes = (url: string) => Promise<ArrayBuffer | null>;

const MANIFEST = '/assets/manifest.json';

/** The cut set's file for a sound id ("music/shop"). */
export function soundUrl(id: string): string {
  return `/assets/${id}.mp3`;
}

/** Where in a loop of `duration` to start at `now`, so every loop of one length plays in step from the mixer's start. */
export function offsetFor(now: number, epoch: number, duration: number): number {
  return duration > 0 ? (now - epoch) % duration : 0;
}

/** Where each file's loop lies, in seconds; a file the manifest gives no loop loops whole. */
export type LoopPoints = Map<string, { start: number; length: number }>;

/** The loop points from the cut set's manifest (`files[].loop`); empty when it cannot be read. */
export function loopPoints(manifest: unknown): LoopPoints {
  const out: LoopPoints = new Map();
  const files = (manifest as { files?: unknown } | null)?.files;
  if (!Array.isArray(files)) return out;
  for (const f of files as { path?: unknown; loop?: { start_s?: unknown; length_s?: unknown } }[]) {
    const start = f.loop?.start_s, length = f.loop?.length_s;
    if (typeof f.path === 'string' && typeof start === 'number' && typeof length === 'number' && length > 0) out.set(f.path, { start, length });
  }
  return out;
}

export async function fetchBytes(url: string): Promise<ArrayBuffer | null> {
  try {
    const res = await fetch(url);
    return res.ok ? await res.arrayBuffer() : null;
  } catch {
    return null; // offline or no volume: silent
  }
}

function ramp(param: AudioParam, value: number, now: number, seconds: number, from?: number): void {
  param.cancelScheduledValues(now);
  param.setValueAtTime(from ?? param.value, now);
  param.linearRampToValueAtTime(value, now + seconds);
}

/** Runs `fn` after `seconds`; a port so a test can run it at once. */
export type Later = (fn: () => void, seconds: number) => void;

const LATER: Later = (fn, seconds) => { setTimeout(fn, seconds * 1000); };

export class Mixer {
  private readonly master: GainNode;
  private readonly epoch: number;
  private readonly kinds = new Map<Kind, GainNode>();
  private readonly gains = new Map<Loop, GainNode>();
  private readonly targets = new Map<Loop, number>();
  private readonly buffers = new Map<string, Promise<AudioBuffer | null>>();
  private readonly playing = new Map<Loop, AudioBufferSourceNode>();
  private readonly starting = new Set<Loop>();
  private readonly points: Promise<LoopPoints>;

  constructor(private readonly ctx: AudioContext, private readonly fetcher: FetchBytes = fetchBytes, private readonly later: Later = LATER) {
    this.master = ctx.createGain();
    this.master.connect(ctx.destination);
    this.epoch = ctx.currentTime;
    this.points = fetcher(MANIFEST).then((bytes) => {
      try {
        return loopPoints(bytes === null ? null : JSON.parse(new TextDecoder().decode(bytes)));
      } catch {
        return loopPoints(null);
      }
    });
    for (const kind of KINDS) {
      const bus = ctx.createGain();
      bus.connect(this.master);
      this.kinds.set(kind, bus);
    }
    for (const loop of LOOPS) {
      const gain = ctx.createGain();
      gain.gain.value = 0;
      gain.connect(this.kinds.get(KIND[loop])!);
      this.gains.set(loop, gain);
    }
  }

  /** The overall gain and each kind's (linear, 0 is silent), moved over a fifth of a second so a slider makes no clicks. */
  volume(overall: number, kinds: Record<Kind, number>): void {
    const now = this.ctx.currentTime;
    ramp(this.master.gain, overall, now, 0.2);
    for (const kind of KINDS) ramp(this.kinds.get(kind)!.gain, kinds[kind], now, 0.2);
  }

  /** The loops decoded or being decoded now: only the current place's, plus any still fading out of the last one. */
  held(): Loop[] {
    return LOOPS.filter((l) => this.buffers.has(l));
  }

  /** Fades each loop whose level changed over `fade` seconds (null is silent). A loop heard for the first time is
   * fetched and started; one gone silent is stopped and its buffer dropped once its fade is over, so a phone holds
   * only the place it is in. */
  set(levels: Record<Loop, number | null>, fade = FADE_S): void {
    const now = this.ctx.currentTime;
    for (const loop of LOOPS) {
      const value = gainOf(levels[loop]);
      if (this.targets.get(loop) === value) continue; // already heading there: leave its fade alone
      this.targets.set(loop, value);
      ramp(this.gains.get(loop)!.gain, value, now, fade);
      if (value > 0 && !this.playing.has(loop) && !this.starting.has(loop)) void this.start(loop);
      if (value === 0) this.later(() => { if (this.targets.get(loop) === 0) this.drop(loop); }, fade);
    }
  }

  /** Plays a sound once over whatever is playing, decoded for the occasion and dropped when it ends. */
  async play(sound: OneShot, db: number): Promise<void> {
    const buffer = await this.load(sound);
    this.buffers.delete(sound);
    if (buffer === null) return;
    const gain = this.ctx.createGain();
    gain.gain.value = gainOf(db);
    gain.connect(this.kinds.get(KIND[sound])!);
    const source = this.ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(gain);
    source.onended = () => { source.disconnect(); gain.disconnect(); };
    source.start();
  }

  private drop(loop: Loop): void {
    const source = this.playing.get(loop);
    if (source !== undefined) {
      source.stop();
      source.disconnect();
      this.playing.delete(loop);
    }
    this.buffers.delete(loop);
  }

  private async start(loop: Loop): Promise<void> {
    this.starting.add(loop);
    const [buffer, points] = await Promise.all([this.load(loop), this.points]);
    this.starting.delete(loop);
    const target = this.targets.get(loop) ?? 0;
    if (buffer === null || target === 0) { // missing, or left before it arrived
      if (buffer !== null) this.buffers.delete(loop);
      return;
    }
    const region = points.get(`${loop}.mp3`) ?? { start: 0, length: buffer.duration };
    const now = this.ctx.currentTime;
    ramp(this.gains.get(loop)!.gain, target, now, FADE_S, 0); // it arrived late: fade in from silence, never jump
    const source = this.ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    source.loopStart = region.start;
    source.loopEnd = region.start + region.length;
    source.connect(this.gains.get(loop)!);
    source.start(now, region.start + offsetFor(now, this.epoch, region.length));
    this.playing.set(loop, source);
  }

  private load(id: string): Promise<AudioBuffer | null> {
    let found = this.buffers.get(id);
    if (found === undefined) {
      found = this.fetcher(soundUrl(id)).then(async (bytes) => {
        if (bytes === null) return null;
        try {
          return await this.ctx.decodeAudioData(bytes);
        } catch {
          return null; // not audio (an error page): silent
        }
      });
      this.buffers.set(id, found);
    }
    return found;
  }
}
