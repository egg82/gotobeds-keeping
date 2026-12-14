"""Lettice's visit in Spread thin (day 423) after her own forgetting and her boy's walks: each state of the two reads
one set of scenes, with her way started or not, and the forgetting's own line is told with the boy's or in place of it."""
import pytest

from tests.ending_contract.test_spread_thin import LETTICE, STARTED, _in, _on

FORGET = ["brother_burnt", "declined", "none", "left", "owed", "unmet"]
BOY = ["boy_sleep_tea", "boy_awake", "boy_asked", "boy_myrtle", "declined", "none", "left"]
HELPED = {"boy_sleep_tea": "spread_boy_sleeps", "boy_awake": "spread_boy_home", "boy_asked": "spread_boy_asked"}
WALKING = ("boy_myrtle", "declined", "none")


def _expected(forget: str, boy: str, started: bool) -> list[str]:
    told = {"brother_burnt": "forgot", "declined": "remembers"}.get(forget)
    gone = "_gone" if forget == "brother_burnt" else ""
    if started:
        line = "spread_lettice_forgot" if forget == "brother_burnt" else "spread_lettice_remembers"
        walks = [f"spread_boy_walks{gone}"] if boy in WALKING else []
        return ["spread_lettice", line, *walks, "spread_lettice_walks"]
    if boy in HELPED:
        return ["spread_lettice_boy", f"{HELPED[boy]}{gone if boy == 'boy_asked' else ''}",
                *([f"spread_lettice_boy_{told}"] if told else [])]
    return [f"spread_lettice_{told}_unstarted"] if told else []


@pytest.mark.parametrize("started", [True, False])
@pytest.mark.parametrize("boy", BOY)
@pytest.mark.parametrize("forget", FORGET)
def test_lettice_tells_her_forgetting_and_her_boy_once_each_in_every_state(forget: str, boy: str, started: bool):
    state = _in(results=(("lettice_forget", forget), ("lettice_son_walks", boy)), learned=STARTED if started else STARTED[:2])
    assert _on(state, LETTICE) == _expected(forget, boy, started)
