// The volume sliders: each kind of sound follows its own slider and leaves the others alone, the overall scales all
// three (an effect is never louder than the overall allows), and 0 on any slider is gain 0, never a floor. The old
// quiet, medium and loud keep today's levels.
import assert from 'node:assert/strict';
import { Mixer } from '../../src/sound/engine';
import { gainOf, KIND, levels, sliderGain, volumes } from '../../src/sound/mix';
import { Ctx, files, heardAt, settle } from './fakes';

const near = (a: number, b: number, why: string) => assert.ok(Math.abs(a - b) < 1e-9, `${why}: ${a} vs ${b}`);

near(sliderGain(100), gainOf(0), 'the top is 0 dB');
near(sliderGain(80), gainOf(-7), 'position 80 is the old medium');
near(sliderGain(60), gainOf(-14), 'position 60 is the old quiet');
assert.equal(sliderGain(0), 0, '0 is silent');
assert.ok(sliderGain(1) > 0 && sliderGain(1) < sliderGain(2), 'and 1 is the quietest sound, rising from there');
assert.equal(KIND['ambience/gust'], 'effects');
assert.equal(KIND['ambience/door_bell'], 'effects');
assert.equal(KIND['ambience/clock'], 'room');
assert.equal(KIND['music/back_room'], 'music');

const FILES = { '/assets/music/shop.mp3': 8, '/assets/ambience/rain.mp3': 3, '/assets/ambience/clock.mp3': 4, '/assets/ambience/gust.mp3': 2 };
const ctx = new Ctx();
const mixer = new Mixer(ctx as unknown as AudioContext, files(FILES, { files: [] }), () => {}); // a stand-in context -- node has no Web Audio
mixer.set(levels({ place: 'shop', weather: 'rain' }));
await settle();
const src = (seconds: number) => ctx.sources.find((s) => s.buffer?.duration === seconds)!;
const [music, rain, clock] = [src(8), src(3), src(4)];
const heard = () => [heardAt(music), heardAt(rain), heardAt(clock)];
const apply = (p: { volume: number; music: number; room: number; effects: number }) => { const v = volumes(p); mixer.volume(v.overall, v.kinds); };
const shopMusic = 1, shopRain = gainOf(-4), shopClock = gainOf(-14);

apply({ volume: 100, music: 100, room: 100, effects: 100 });
near(heardAt(music), shopMusic, 'control: at the top a loop plays at its own level');
near(heardAt(rain), shopRain, 'control: the rain too');

apply({ volume: 100, music: 50, room: 100, effects: 100 });
near(heardAt(music), shopMusic * sliderGain(50), 'the music slider scales the music');
near(heardAt(rain), shopRain, 'and leaves the room alone');
near(heardAt(clock), shopClock, 'the clock too');

apply({ volume: 100, music: 100, room: 30, effects: 100 });
near(heardAt(rain), shopRain * sliderGain(30), 'the room slider scales the rain');
near(heardAt(clock), shopClock * sliderGain(30), 'and the clock');
near(heardAt(music), shopMusic, 'and leaves the music alone');

apply({ volume: 70, music: 40, room: 90, effects: 100 });
near(heardAt(music), shopMusic * sliderGain(70) * sliderGain(40), 'effective gain is the overall times the kind: music');
near(heardAt(rain), shopRain * sliderGain(70) * sliderGain(90), 'effective gain is the overall times the kind: room');

// one-shots: effects follow their own slider and the overall, never above it
await mixer.play('ambience/gust', 0);
const gust = ctx.sources.at(-1)!;
apply({ volume: 100, music: 100, room: 100, effects: 100 });
near(heardAt(gust), 1, 'control: a gust at the top plays at its own level');
apply({ volume: 60, music: 100, room: 100, effects: 100 });
near(heardAt(gust), sliderGain(60), 'an effect is no louder than the overall allows');
near(heardAt(music), shopMusic * sliderGain(60), 'as the music is no louder');
apply({ volume: 100, music: 100, room: 100, effects: 25 });
near(heardAt(gust), sliderGain(25), 'the effects slider scales the effect');
near(heardAt(music), shopMusic, 'and leaves the music alone');
apply({ volume: 60, music: 100, room: 100, effects: 25 });
near(heardAt(gust), sliderGain(60) * sliderGain(25), 'overall and kind multiply');
await mixer.play('ambience/gust', 0);
near(heardAt(ctx.sources.at(-1)!), sliderGain(60) * sliderGain(25), 'a cue played after the sliders moved obeys them too');

// zero is silent, on each slider, and only that slider's sounds
apply({ volume: 100, music: 0, room: 100, effects: 100 });
assert.deepEqual(heard().map((g) => g === 0), [true, false, false], 'music at 0 silences the music only');
apply({ volume: 100, music: 100, room: 0, effects: 100 });
assert.deepEqual(heard().map((g) => g === 0), [false, true, true], 'room at 0 silences the room only');
apply({ volume: 100, music: 100, room: 100, effects: 0 });
assert.equal(heardAt(gust), 0, 'effects at 0 silences the effects');
assert.ok(heardAt(music) > 0 && heardAt(rain) > 0, 'and nothing else');
apply({ volume: 0, music: 100, room: 100, effects: 100 });
assert.deepEqual([...heard(), heardAt(gust)].map((g) => g === 0), [true, true, true, true], 'overall at 0 silences everything');
apply({ volume: 100, music: 100, room: 100, effects: 100 });
assert.ok(heard().every((g) => g > 0) && heardAt(gust) > 0, 'control: moving them back brings everything back');
