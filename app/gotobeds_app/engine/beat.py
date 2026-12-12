"""The kind of beat a command advanced: the one classifier the sim's pacing readout prices by and the save's
`save.command` log line names, so the two cannot drift."""

from .commands import (Burn, CallBack, Choose, Command, Daylight, Decline, EndSlot, FindClue, HandOver, Introduce, IntroduceShop, LetItGo, Make, Name, Next,
                       MoveAside, Renew, Serve, SetAside, Source, StayUp, Terms, Thread, Trade, Unthread, Wait, WaitFor)
from .state import State

KINDS: dict[type[Command], str] = {
    Serve: "serve", Make: "make", HandOver: "hand_over", SetAside: "set_aside", MoveAside: "set_aside", Thread: "keeping", Unthread: "releasing",
    CallBack: "calling_back", Daylight: "daylight", Burn: "forgetting", Renew: "renew", Wait: "wait", Trade: "trade", Decline: "decline", LetItGo: "let_it_go",
    Choose: "choose", Terms: "terms", Source: "source", EndSlot: "end_slot", WaitFor: "wait_for", StayUp: "stay_up",
    FindClue: "find_clue", Name: "name", Introduce: "introduce", IntroduceShop: "introduce"}
"""The kind of every command but Next, whose kind depends on what it did; a night working by `State.workings`'s name."""


def beat_kind(command: Command, before: State, after: State) -> str:
    """The kind a command is priced as, from its type and the state fields applying it changed: a Next that closed a
    terms asking (`State.terms` grew) is `closes_terms`, one that saw a scene (a `"seen"` result) is `scene`, and any
    other lets a visit go."""
    if not isinstance(command, Next):
        return KINDS[type(command)]
    if len(after.terms) > len(before.terms):
        return "closes_terms"
    return "scene" if any(r == "seen" for _, r in after.results[len(before.results):]) else "let_go"
