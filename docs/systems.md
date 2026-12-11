# Systems

The inventory an agent checks before building something new (`CLAUDE.md`, the fit pass): what kind of thing is this,
and which row below already answers that question? Extend or combine that system; add a row only when none fits, and
say why in the issue's "Fits into:" line. Update the area file's row, and this index's line, in the same change that adds, merges or retires a system.

Every row is planned from the design doc and Ostmere's inventory; "Where" stays empty until a row has code. Each cell is about a sentence; how a system works and why goes in `decisions.md`. The rows live in the area files under `docs/systems/`: below is every system, a line each, under its area. Read this index, then the area file whose row you need. Code and docs cite a row by its file and name: `docs/systems/engine.md, "Commands"`.

## What counts as a system

A **system** sits behind the service locator, so its implementation can be swapped: a Null Object for tests and
tools, a fast stand-in for the simulator. That costs an interface and a registration, so a thing earns it only by
passing all four:

1. **Many callers, across packages.** One caller is a function call.
2. **One question, behind a narrow interface.** If the interface keeps widening, it is two systems.
3. **A second implementation is plausible.** A null, an A/B rule, a faster variant.
4. **It owns a policy or state**, not a data shape.

Rows that fail the test are still listed, marked Module or Data, so the next agent finds them.

## The engine: [systems/engine.md](systems/engine.md)

- [Day and slots](systems/engine.md): the dated calendar, which slot it is and whether it is open.
- [Commands](systems/engine.md): what the player did, in order; replay; the counter's remedies.
- [Chance](systems/engine.md): which vignette a done front-room slot closes on.
- [Supply calendar](systems/engine.md): what arrives when, and the certain days.
- [Commissions](systems/engine.md): accepted promises, deadlines, what a miss does.
- [Patrons](systems/engine.md): each patron's trust, band and way back to Ebba.
- [Grimoire](systems/engine.md): what the player knows, and Ebba's notes.
- [Costs](systems/engine.md): what the shopkeeper has spent, by kind of working.
- [Endings](systems/engine.md): which ending the save reaches and how it is coloured.
- [The marsh's hold](systems/engine.md): the water mark chalked on the church door each Saturday.

## Minigames: [systems/minigames.md](systems/minigames.md)

- [Diagnosis chart](systems/minigames.md): reading a customer's symptoms off a feature table.
- [Witch bottle](systems/minigames.md): a calling back: layers acting on the layer beneath.
- [Ring threading](systems/minigames.md): a keeping: charms acting on their neighbours.
- [Unthreading](systems/minigames.md): a releasing: a cascade of removals from a ring.
- [Forgetting](systems/minigames.md): fire spreading through a bound bundle.
- [Guided first puzzle](systems/minigames.md): one allowed action per step, and the shop's introductions.

## Content: [systems/content.md](systems/content.md)

- [Content loader and checks](systems/content.md): the game's content data, read and checked at load.
- [Simulator](systems/content.md): whether every shown number comes true and every case solves.

## The app: [systems/app.md](systems/app.md)

- [Saves](systems/app.md): several per account, each a seed plus command log.
- [Accounts and sign-in](systems/app.md): who is asking, and how often a client may ask.
- [Achievements](systems/app.md): what an account has earned across playthroughs.
- [Service locator](systems/app.md): which implementation answers each system.
- [Logs and retention](systems/app.md): what happened, and what piles up.
- [Page shell](systems/app.md): the page's state and views; which build it runs.
- [Action vocabulary](systems/app.md): every player action once: label, outcome, region.
