// The room carries the hour: the stage each slot and hours-left pair reaches, and the window's depths in order. From the
// API's captured states where a state is needed.
import assert from 'node:assert/strict';
import type { StateView } from '../../src/api';
import { counterFrom } from '../../src/counter/facts';
import { hourOf, lightHour, stageOf } from '../../src/counter/room/hour';
import { propId, sillOf, skyOf, skyText, weathered } from '../../src/counter/room/season';
import { depths } from '../../src/counter/room/view';
import bryonyState from './fixtures/bryony_state.json';
import nightEmpty from './fixtures/night_empty_counter.json';
import walkScene from './fixtures/walk_scene.json';
import { viewScale } from '../../src/counter/window-sheet';

const morning = counterFrom(bryonyState as StateView).slot;
assert.equal(stageOf(morning), 0, 'a fresh morning is the early stage');
assert.equal(stageOf({ ...morning, hoursLeft: 2 }), 1, 'later in the morning');
assert.equal(stageOf({ ...morning, id: 'afternoon', hoursLeft: 4 }), 2);
assert.equal(stageOf({ ...morning, id: 'afternoon', hoursLeft: 1 }), 3);
assert.equal(stageOf({ ...morning, id: 'afternoon', hoursLeft: 4, closed: true }), 3, 'a closed slot reads late');
const night = counterFrom(nightEmpty as StateView).slot;
assert.equal(night.id, 'night');
assert.equal(stageOf(night), 4);
assert.equal(stageOf(null), 1, 'before a save, the late morning');

const stages = [0, 1, 2, 3, 4].map((s) => hourOf(s === 4 ? night : { ...morning, id: s < 2 ? 'morning' : 'afternoon', hoursLeft: s % 2 === 0 ? 4 : 1 }));
assert.deepEqual(stages.map((h) => h.stage), [0, 1, 2, 3, 4]);
for (let i = 1; i < stages.length; i++) {
  assert.ok(stages[i]!.fog > stages[i - 1]!.fog, 'the fog thickens through the day');
  assert.ok(stages[i]!.light <= stages[i - 1]!.light, 'the light never comes back');
}
assert.deepEqual(stages.map((h) => h.candle), ['candle_0', 'candle_0', 'candle_1', 'candle_2', 'candle_3'], 'the candle burns down');

// A scene line's light sets the hour in place of the slot's: dawn is the brightest and not dusk, four in the morning the
// darkest, and the lamp-lit night between it and dusk.
const [dawn, dusk, lamp, four] = (['dawn', 'dusk', 'lamp', 'four_am'] as const).map(lightHour);
assert.ok(!dawn!.dusk && dusk!.dusk && lamp!.dusk && four!.dusk, 'only dawn draws the day backdrop');
assert.ok(dawn!.light > dusk!.light && dusk!.light > lamp!.light && lamp!.light > four!.light, 'the light falls from dawn to four in the morning');

const ds = depths();
assert.deepEqual(ds.map((d) => d.post), [7, 6, 5, 4, 3, 2, 1], 'drawn back to front');
for (let i = 1; i < ds.length; i++) {
  assert.ok(ds[i]!.bottom < ds[i - 1]!.bottom, 'nearer posts stand lower in the view');
  assert.ok(ds[i]!.edge > ds[i - 1]!.edge, 'the road widens towards the shop');
  assert.ok(ds[i]!.scale >= ds[i - 1]!.scale, 'nearer posts are never smaller');
}

// The season and the weather: the fen props' set, the sill's piece and the weather's fog and light, all from the
// calendar's ids; an id the page does not know draws the plain window.
const winter = skyOf({ season: 'winter', weather: 'snow' });
assert.equal(propId('fen_rock_a', winter), 'fen_rock_a_winter');
assert.equal(propId('fen_rock_a', skyOf({ season: 'thaw', weather: null })), 'fen_rock_a', 'the thaw keeps the plain props');
assert.equal(propId('fen_rock_a', skyOf(null)), 'fen_rock_a');
assert.equal(sillOf(winter), null, 'winter sets no piece on the sill');
assert.equal(sillOf(skyOf({ season: 'harvest', weather: null })), 'sill_harvest');
assert.equal(sillOf(skyOf({ season: 'someday', weather: null })), null);
assert.equal(sillOf(skyOf(null)), null);
assert.deepEqual(weathered(0.5, 1, skyOf({ season: 'green', weather: null })), { fog: 0.5, light: 1 }, 'ordinary weather changes nothing');
assert.ok(weathered(0.5, 1, skyOf({ season: 'green', weather: 'fog' })).fog > 0.5, 'fog thickens the fog');
assert.ok(weathered(0.9, 1, skyOf({ season: 'green', weather: 'fog' })).fog <= 1, 'the fog stays in range');
assert.ok(weathered(0.5, 1, skyOf({ season: 'green', weather: 'rain' })).light < 1, 'rain dims the light');
assert.equal(skyText(winter), 'Winter · snow');
assert.equal(skyText(skyOf({ season: 'harvest', weather: null })), 'Harvest');
assert.equal(skyText(skyOf({ season: null, weather: 'fog' })), null);

// Sleep spent shows at every hour: the candle burns lower, the light falls, the fog thickens; the stage never moves.
const rested = hourOf(morning);
const weary = hourOf({ ...morning, sleepBand: 2 });
assert.equal(weary.stage, rested.stage);
assert.ok(weary.light < rested.light && weary.fog > rested.fog);
assert.equal(weary.candle, 'candle_2');
assert.equal(hourOf({ ...night, sleepBand: 3 }).candle, 'candle_3', 'the candle stops at the last strip');

// The still figure: the server names her post on day 7's clear morning and none on a foggy one; the window sheet's view
// scale is the whole number that lets the 128 px backdrop cover its pane.
assert.deepEqual(counterFrom(walkScene as StateView).figures, [7], 'the first clear morning shows her at the far post');
assert.deepEqual(counterFrom(bryonyState as StateView).figures, [], 'fog hides her');
assert.ok(ds.some((d) => d.post === 7), 'the far post is one of the drawn depths');
assert.equal(viewScale(600, 375), 5);
assert.equal(viewScale(256, 300), 3, 'the taller side decides');
assert.equal(viewScale(0, 0), 1, 'never under 1, before the pane is laid out');
