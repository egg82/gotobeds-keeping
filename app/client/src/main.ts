import './style.css';
import { applyArt } from './counter/art';
import { TitleScreen } from './front/title';
import { applyPrefs, currentPrefs } from './shell/prefs';
import { StateStack } from './shell/stack';

try {
  sessionStorage.removeItem('gotobeds.boot.reloaded'); // this build's bundle loaded: a later failure may reload again
} catch {
  // storage blocked: the boot reload simply never repeats
}
const root = document.getElementById('game');
if (root === null) throw new Error('index.html has no #game');
applyArt(document.documentElement);
applyPrefs(document.documentElement, currentPrefs());
const stack = new StateStack(root);
stack.push(new TitleScreen(stack));
