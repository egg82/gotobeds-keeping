// Day one's guided first puzzle: Bryony asks for something for Gran, and the table leaves Bryony's own condition
// standing. Keyed on this case's piece ids; the text is authored here and the rules it names are the table's.
import type { Script } from './engine';

export const BRYONY_GRAN_TIRED: Script = {
  steps: [
    {
      act: { kind: 'mark', feature: 'bryony_yawning', mark: 'yes' },
      lights: [{ kind: 'feature', id: 'bryony_yawning' }],
      do: 'Mark her yawn Yes.',
      why: 'She yawned in the middle of asking. "Gran\'s worn out" says No to a yawn, so Yes crosses it out.',
    },
    {
      act: { kind: 'mark', feature: 'gran_opinions', mark: 'yes' },
      lights: [{ kind: 'feature', id: 'gran_opinions' }],
      do: "Mark Gran's opinions Yes.",
      why: 'Bryony says Gran still has an opinion on everything. "Gran\'s low" says No to that, so Yes crosses it out.',
    },
    {
      act: { kind: 'condition', id: 'bryony_sleepless' },
      lights: [{ kind: 'condition', id: 'bryony_sleepless' }],
      do: 'Pick "Bryony\'s not sleeping".',
      why: 'It is the only condition still standing.',
    },
    {
      act: { kind: 'remedy', id: 'sleep_tea' },
      lights: [{ kind: 'remedy', id: 'sleep_tea' }],
      do: 'Pick sleep tea.',
      why: 'The grimoire lists it for "Bryony\'s not sleeping".',
    },
    {
      act: { kind: 'commit' },
      lights: [],
      do: 'Settle on it.',
      why: 'Your marks were only pencil, and could be rubbed out. Settling on it gives Bryony your answer.',
    },
  ],
  walk: [
    'Her yawn crossed out "Gran\'s worn out", and Gran\'s opinions crossed out "Gran\'s low".',
    'She asked for Gran, but the condition left standing was her own: "Bryony\'s not sleeping".',
  ],
};
