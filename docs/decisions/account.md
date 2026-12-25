# Decisions: the account, saves and tracing

Part of the game's decisions. The index, and how to cite a section, is `docs/decisions.md`.

## Leaving to the menu comes back to the same place

The player may go to the menu at any point, load the save, and be exactly where they were: the same reply on the slip,
the same line of a scene, an introduction's line still
showing. Nothing they had not read is skipped.

Where the reader is is not game state, so it never goes in the log. Each save keeps one place beside it (`save_places`):
the log length and the showing (day, slot and the beat at the counter) it was written for, what the last command said
with the faces to draw it with, the slip's line, whether the pages are open, and an introduction's line. Every command
writes the place it leaves: a new reading of what it said at its first line, or, for a command that says nothing,
passes no day and leaves the same showing (a make at the mortar, a clue found on the shelves), the reading it found.
The page tells the server each time the reading moves (one write in flight, the newest waiting; the last write wins)
and draws the counter from the place on every load. The rules never read it, replay never sees it, and neither the
log's cap nor the daily command limit counts it. A place written at another log length, or for another showing (a
content change moved the beat), is passed over for the start of the current beat, which is where every save opened
before places were kept. Menu stays live through a guided First for the same reason.

A reload or a closed tab comes back the same way from a screen laid over the counter, where Menu cannot be reached.
The place also holds the screens open over the counter, bottom first: one sheet, the diagnosis, the opening's lines
or the back room, and over the back room one sheet or working (a ring's own sheet among them, a renewal's kept by its ring and a one-tap releasing's by its visit). Each holds what the page drew on it that the rules
never saw: the wait whose costs are open on the calendar, the shelves' order, the grimoire's page, who each mortar card
is for, a working's or the diagnosis's pencilled plan, the opening's line, and whether the back room's table reads what
the place's command said or its note. The page tells the server whenever these change; the server holds them to their
shapes and to the order screens can stand in, and refuses any other write. A command's place opens no screen, and the
page writes what it still shows once the command lands. On load the page opens each screen again only while it still
can (the visit still at the counter, the working still offered and workable) and keeps only the plan that still fits
the case, so a stale screen falls back to the screen's start or to the counter. A charm picked up or a jar lifted is
kept too. A walk-through after a played commit is kept as which surface and visit it follows, and no text: reading
it, the server checks the log's last command is that commit and serves the save as it stood before it, from which the
page draws the header and the locked plan as the walk-through did. One the log does not bear out, or whose
log a later release's rules refuse to replay, falls back to where its Back leads, the counter's reply or the back room's table reading what the commit said. The opening's lines are
served through the command that signs, so a reload after signing reads them again from the same line. A name typed in
the ledger and not yet signed is the one thing kept in the browser rather than the place: it is the player's own words
before they are a command, so it never goes to the server or a log, and signing clears it; a browser whose storage is
missing or refuses shows the field empty.

- **Rejected:** a command per line read. It would grow the log by every tap, count against the cap and the daily
  limit, and make replay carry reading that changes nothing the rules know.
- **Rejected:** keeping the place in the browser. The page would decide what survives, and another device, or a
  cleared browser, would open somewhere else.

## The account is the browser

No sign-up, password or email: the first game a browser starts makes an anonymous account held by a session cookie,
and a short transfer code, good once for ten minutes, joins another browser to it. A join merges the two accounts:
the joining browser's saves move into the code's account, refused when together they would pass the cap on saves, so
nothing is lost by joining. Sessions do not expire yet. A client may make ten new accounts and ten code guesses an
hour, each counted under a keyed hash of its address, never the address itself. An account a week old with no save,
no session or code from the last week is deleted by the next new account's writer. Holding an achievement spares an
account too, or deleting a last save would take them with it; so deleting a last save is allowed.
Before a join commits, the page shows what will move; that preview counts as a code guess, so it cannot be used to
guess codes. An account may make ten codes an hour, and a new code ends the old one. A client may send 5,000 commands
in a UTC day, under the same keyed hash: far above any play measured, and the bound on what one client can store,
since nothing prunes a save (the numbers: `docs/engineering/saves.md`, "Replay cost"). The command past it is refused with a
reason the page shows, and nothing is written; nothing on the page counts down to when play goes on.
The cookie is `__Host-gotobeds_session`: browsers refuse a cookie under that prefix from any other subdomain, so a
sibling site cannot set a same-named cookie that moves the browser into another account. A browser still holding the
name from before the prefix, `gotobeds_session`, is read whenever the prefixed cookie is missing or names no session,
with no end date, so a returning player is never handed a fresh account; that request sets the prefixed one, expires
the old, and logs `session.cookie_moved` by account tag. A live prefixed cookie always wins, and a different old one
beside it is logged as `session.cookie_conflict` and left alone.

- **Rejected:** pruning saves to bound what a client stores. A save is earned history, kept until its player deletes
  it; pruning old or idle saves would end that, so the bound is the rate above.
- **Rejected:** an external sign-in. The game is a public browser game, and a player should never need an account
  elsewhere to keep their saves.

## A playthrough is traced by ids

So a playtest can be followed afterwards, or live, to find what didn't work, the page reports what the player does
between commands, and a reader lays those reports beside the save's commands (owner, on #322). The page
(`app/client/src/telemetry.ts`) reports a minigame opened and closed, with how long it was open; each pencilled step
added or undone, by the key of its control; each refused tap, by the key of what shook; the rules opened; every
screen, sheet and grimoire section opened; how long each line stayed on screen before the next replaced it; where the
player was when the page was hidden or closed, one beacon per leave, armed again when the page comes back; each main-thread task
the page was blocked on for over a second, by its length and the screen it happened on (so a gap in the trace with no
stall points at the host or the network); and the page's own errors, each by its class name (`TypeError`, or `rejected` for a rejection that is not an Error) and the file and line of the top frame, never its message, which can quote what the player typed. Each report carries the
save and the seconds since that save's previous report in the same page load.

Ids, counts and durations only: never a line's words or anything the player typed. The api (`POST /api/page-events`)
holds each report to a fixed schema per kind: a field it does not name is dropped, and an unknown kind, an id with room
for a sentence (anything with a space), a field past its limit or a body over 2 KiB is refused and not logged. Each
report it accepts is one `page.event` log line, and nothing is stored, so retention is Loki's. It is always on, so it
asks no consent. A page load sends at most 3000 reports, 20 errors, 20 leaves and 20 stalls, so a loop cannot flood the logs, and
the page's side is a silent no-op until the page starts it and whenever a send fails.

- **Rejected:** checking that the save belongs to the session's account before logging. It costs a database read per
  report, and a forged report can only add noise to a trace that is read for tuning.
- **Rejected:** a third-party analytics service. Reports go only to the game's own api.
- **Rejected:** keeping reports in the database. They matter while a playtest is read; the commit time on each of the
  save's commands is the record that outlives log retention.

## Achievements belong to the account, not the save

They persist across playthroughs, so they double as the record of endings and ways seen. A locked one shows its title,
never its condition. No hint the design depends on lives only in an achievement.

They live on the account, in a table of their own beside the saves, never in a save's log: deleting the save that
earned one keeps it, a join gives the code's account every one the joining account held, and an account holding one
is never pruned. The server decides: after every command it records each jar the save's state has earned, read from
fields other systems already derive (a way's finishing piece written, a name on Ebba's list, the Saltcote count taken
and not what it has always been, a kind of working done, a concluded reply's `meets`, the ending fixed on the save),
never from text. The condition
is content (`earned_by`) and is never served; the page gets each jar's title, and its label only once earned.

The shelf holds one jar per step along each way that content can reach today: each way's page finished (Bryony, Wat,
Abner, Lettice), a first name on Ebba's list, the Saltcote count moved, a first releasing, and a first real problem met;
and one per ending in `app/gotobeds_app/content/data/story/endings.json`, keyed on its id. Titles and labels are drafts; an ending jar's title is the
ending's name and its label names only the patrons that ending is about. A locked ending jar shows no title, only dust, since an ending's name is a spoiler and the other jars' titles
aren't (design ruling on #103): the jar's content says so with `spoiler: true`, never the kind of its condition.

Shown as a sheet from the back room's edge shelf, and from the saves board on the front page, where a returning player
looks back: an earned jar is lit gold glass with Ebba's label on it, one not yet earned is grey glass under dust with
no label at all and its title beneath. A blank label means a memory spent ("What the workings cost, and why each cost
bites"), so no jar on the shelf ever carries one.

A newly lit jar gets a quiet cue in the fiction, not a popup (design ruling on #103): the back room's shelf glints, a
still frame with nothing animated, until the shelf is opened. Each jar on the account records whether it has been seen
since it was lit, so the glint survives a reload; opening the shelf marks only the jars it showed.

- **Rejected:** keeping achievements in the save log, or deriving them from the account's saves when asked. Either
  loses them when the save that earned them is deleted, which this section exists to prevent.
- **Rejected:** a popup when a jar is lit. A jar nobody knows lit might as well not exist, but the cue belongs in the
  room.
