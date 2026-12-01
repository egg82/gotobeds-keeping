// Day one's guided first puzzle: Bryony asks for something for Gran, and the table leaves Bryony's own condition
// standing. Keyed on this case's piece ids; the text is authored here and the rules it names are the table's.
import type { Script } from './engine';

export const BRYONY_GRAN_TIRED: Script = {
  steps: [
    {
      act: { kind: 'mark', feature: 'bryony_yawning', mark: 'yes' },
      lights: [{ kind: 'feature', id: 'bryony_yawning' }],
      text: 'She yawned. Mark it Yes. A mark crosses out each condition that says No to it.',
    },
    {
      act: { kind: 'mark', feature: 'gran_opinions', mark: 'yes' },
      lights: [{ kind: 'feature', id: 'gran_opinions' }],
      text: 'Gran still argues, so mark it Yes. Anything that says No to that is crossed out as well.',
    },
    {
      act: { kind: 'condition', id: 'bryony_sleepless' },
      lights: [{ kind: 'condition', id: 'bryony_sleepless' }],
      text: 'One condition is left standing. Pick it: your marks crossed out the others.',
    },
    {
      act: { kind: 'remedy', id: 'sleep_tea' },
      lights: [{ kind: 'remedy', id: 'sleep_tea' }],
      text: 'The grimoire lists sleep tea for it. A remedy only works on the conditions it is listed for.',
    },
    {
      act: { kind: 'commit' },
      lights: [],
      text: 'Everything so far was pencil. Giving the remedy is what counts.',
    },
  ],
  walk: [
    'Her yawn crossed out Gran\'s worn out. Gran\'s opinions crossed out Gran\'s low.',
    'Bryony\'s not sleeping was the one left, so the tea is for Bryony.',
    'She asked about Gran. The marks pointed at her.',
  ],
};
