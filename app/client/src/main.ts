import './style.css';
import { CounterState } from './counter/state';
import { StateStack } from './shell/stack';

try {
  sessionStorage.removeItem('gotobeds.boot.reloaded'); // this build's bundle loaded: a later failure may reload again
} catch {
  // storage blocked: the boot reload simply never repeats
}
const root = document.getElementById('game');
if (root === null) throw new Error('index.html has no #game');
const stack = new StateStack(root);
stack.push(new CounterState(stack));
