# Gotobed's Keeping

A single-player cozy-dark apothecary game for the browser (PWA first), hosted on a `yggdrasil.pub` subdomain. Game
rules the code keeps: `docs/decisions.md`, an index with a line per decision. The design doc, the story bible and the
village bible live in `docs/story/`, indexed by `docs/story.md`; where the bible and the design doc differ, the bible
wins. Read the decisions index, then the area file under `docs/decisions/` that your change touches, before designing anything.
The queue is the Gotobed's Keeping: Work board (https://github.com/users/egg82/projects/4): issues, top first, and a PR
that finishes one says `Closes #n` (`Part of #n` when it finishes only part).
How code is built and shipped, the pod split, the two sites and the rules carried over from Ostmere:
`docs/engineering.md`, an index in the same shape over `docs/engineering/`. The inventory of systems: `docs/systems.md`, an index over `docs/systems/`.
**Load the `agentic-engineering` skill before changing anything here**, and name it in every writer's brief.
Every change reaches `main` through a pull request (`gh pr create`); the merge waits on CI's `ci-ok` check, and the
implementing session merges its own PRs once it is green, and seeds the sites' assets volumes with `tools/assets/seed.sh`
as needed (the owner's standing approvals). Locally,
run only the tests a change touches plus the structural gates. A push to `main` releases the image, and Flux deploys
it to both sites from the registry.

**An ask that adds a new kind of thing (a system, new data, a new roll or schedule) starts with a fit pass, not a
design:** what is it an instance of, which system in `docs/systems.md` already does that kind of thing, and how do
games usually solve it (Nystrom's Game Programming Patterns: read the chapter, not a summary; the Gang of Four)?
Extend that system or combine the two; build a new one only when none fits, and say why. Its issue carries a
"Fits into:" line. Tweaks to lines, art and numbers need no fit pass.

**Never raise a limit or loosen a check to get a change through; split, reduce or report instead** (the gates:
`docs/engineering/writing-code.md`, "Structural gates").

**A test stays only where the break would be silent or can't be undone.** A fixed bug gets no test of its own, and a
slow test is first a question of whether to keep it, never split to fit the limit
(`docs/engineering/writing-code.md`, "Which tests are kept").

Rules that must hold even if nothing else was read:

- **The bought art never enters git, the image or any public place**; this repo and its image are public. It is
  served from each site's assets volume (`docs/engineering/shipping.md`, "Assets"). Screenshots of the game for the README are
  the one exception (owner, 2026-11-30); the art files themselves never are.
- **Every line the player sees gets a `writing-craft` pass before it ships** (UI text, characters' lines, the README):
  no LLM tells, one voice across the UI, each character in their own voice from the story bible. The owner judges the
  bible, not the lines: that pass is the review, so don't queue lines for him.
- **Real art only**: no agent draws or redraws a sprite. Load the `sprite-catalog` skill before any art work.
- **The server decides; the page draws.** Every player action is an API call against `openapi.json`.
- **Nothing is timed and chance never decides progress** (`docs/decisions/days.md`, "Time is spent, never raced" and "The game
  is deterministic; chance decides flavour only").
- **Behaviour keys on fields, never on words in text.**
- **No household names in any tracked file**; fixtures name sites `site-a` and `site-b`.
- **Logs carry ids and counts, never player text or secrets.**
