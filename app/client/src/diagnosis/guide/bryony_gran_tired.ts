// Day one's guided first puzzle: Bryony asks for something for Gran, and the table leaves Bryony's own condition
// standing. Keyed on this case's piece ids; the text is authored here and the rules it names are the table's.
import type { Script } from './engine';

export const BRYONY_GRAN_TIRED: Script = {
  steps: [
    {
      act: { kind: 'mark', feature: 'bryony_yawning', mark: 'yes' },
      lights: [{ kind: 'feature', id: 'bryony_yawning' }],
      do: 'Mark her yawn Yes.',
      why: "She yawned as she asked. Yes crosses out Gran's worn out, which says No.",
    },
    {
      act: { kind: 'mark', feature: 'gran_opinions', mark: 'yes' },
      lights: [{ kind: 'feature', id: 'gran_opinions' }],
      do: "Mark Gran's opinions Yes.",
      why: "Gran still argues with everyone. Yes crosses out Gran's low.",
    },
    {
      act: { kind: 'condition', id: 'bryony_sleepless' },
      lights: [{ kind: 'condition', id: 'bryony_sleepless' }],
      do: "Pick Bryony's not sleeping.",
      why: 'It is the only condition still standing.',
    },
    {
      act: { kind: 'remedy', id: 'sleep_tea' },
      lights: [{ kind: 'remedy', id: 'sleep_tea' }],
      do: 'Pick sleep tea.',
      why: "The grimoire lists it for Bryony's not sleeping.",
    },
    {
      act: { kind: 'commit' },
      lights: [],
      do: 'Give the remedy.',
      why: 'Until now it was all pencil. This hands it over.',
    },
  ],
  walk: [
    'Her yawn crossed out Gran\'s worn out. Gran\'s opinions crossed out Gran\'s low.',
    'Bryony\'s not sleeping was the one left, so the tea is for Bryony.',
    'She asked about Gran. The marks pointed at her.',
  ],
};
