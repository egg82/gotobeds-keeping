# Design: lessons from an earlier game

Part of the design doc; the index is `docs/story.md`.

## Lessons from an earlier game

An earlier game's decision log already solved several of this game's problems; these carry over as rules.

- **Chance decides flavour, never progress.** Which villager comes in and what they say can be random; whether an ingredient arrives or a puzzle can be solved cannot. Use seeded shuffle bags.
- **Every shown number comes true.** A supply date on the calendar or a cost on a commission that doesn't hold is a defect, checked by the simulator.
- **Every option offered works as worded,** and none is offered twice. Duplicate and impossible options were a recurring bug in an earlier game.
- **Choice, not protection.** Keep the rules that guarantee the tools work; drop the ones that stop a player choosing badly. No "suggested best" button, no auto-pick, no plan written for the player.
- **Every answer keeps a consequence,** landing later as a line that refers back, so the player can trace it. A decline gets a small named echo.
- **What can be tapped looks tappable,** far more obviously than seems needed. An earlier game hid a control behind a red line and no player ever found it.
- **Every stretch has a stated aim** in the story's voice, after testers asked "so I just click buttons?". A silent wait is explained where it appears.
- **A story line stays until it can be read.** An earlier game took ten-odd fixes to stop lines timing out before players finished them.
- **Code chooses, the prompt carries.** If an LLM writes runtime lines, every choice is made in code first, facts are passed as attributes, failures fall back to an authored line, and a daily budget caps cost. A line ships only if it is true in every state it can fire in.
- **The simulator fails only on invariants:** a commission whose ingredient never arrives, a puzzle with no solution, a calendar date that doesn't hold, a softlock. Rhythm is a printed readout, never a threshold.
- **Testing:** one cold tester at a time, fix between testers, stop after three clean testers in a row; the observer stays silent, and a tester's proposed fix is discarded.

