"""Ebba's figure on the causeway as content (docs/decisions/marsh.md, "Ebba comes up the causeway with the forbidden
work"): the lines that say where she stands when the window can't show her. Format, in `figure.json` (an optional
content kind; without it nothing is said):

```
figure:  {"at_step": scene id (opening the morning she reaches the back step, then riding along after the
          beats of each played day's morning after), "passing": line id (the short line the skip and wait previews list while she stands there on
          days that pass unplayed), "jar": line id (the line a tap on Ebba's blank jars says), "source"}
```

Her reports and Bryony's gauge line are riding scenes (`days.riding`), each naming its post on a `when` on `hold`'s
`report`. What the ids name is checked across kinds (`content/checks.py`)."""

from dataclasses import dataclass
from typing import Any

from ...fields import at, faults_as, obj, text
from ..error import ContentFormatError, source


@dataclass(frozen=True)
class Figure:
    at_step: str
    passing: str
    jar: str
    source: str


@faults_as(ContentFormatError)
def figure_from_data(data: Any, where: str = "") -> Figure:
    o = obj(data, where, ("at_step", "passing", "jar", "source"))
    return Figure(text(o["at_step"], at(where, "at_step")), text(o["passing"], at(where, "passing")), text(o["jar"], at(where, "jar")), source(o, where))
