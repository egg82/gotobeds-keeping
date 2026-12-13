"""The shopkeeper's account book (docs/systems/content.md, "Content loader and checks"): the ledger the opening shows and a page
for each villager. The engine never reads it; the API shows it, and `check_content` checks it against the villagers
and scenes. Format, in `book.json` (an optional content kind, empty when absent):

```
book:     {"opening"?: opening, "pages": [page, ...]}
opening:  {"scene": scene id (its lines are the opening's, read after the player signs the ledger),
           "went": "MM-DD" (the day Ebba walked out; no entry of hers may be dated after it, and the Everyone else
                    ending's figure arrives on its anniversary: `content/book_checks.py`),
           "ebba": [{"on": "MM-DD", "text": str}, ...] (at least 1; Ebba's last entries, in her hand on the ledger's
                   left page, each shown as its date and then its text),
           "news": line id (the line of its scene from which the ledger shows the news: the dated lines with nothing
                   written, and the jar label),
           "blank": int >= 1 (how many dated lines follow her last entry, from the day she went, with nothing written
                    beside them: the ledger shows the news),
           "label": str (one of her jar labels, shown with the opening's last line), "source"}
page:     {"villager": id, "trades": str (what they trade in kind), "ebba": [str, ...] (Ebba's labels for them, in her
           hand), "remedy"?: counter remedy id (the remedy her labels here are about: when nothing brings it in again, the
           trade card and the shelf draw them under its no-more line), "source"}
```

A second page for one villager is `duplicate_id` at `pages[i].villager`. Every string is display text only."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from ..fields import Fault, at, count, faults_as, listed, month_day, obj, text, texts
from ..when import MonthDay
from .error import ContentFormatError, source

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")


@dataclass(frozen=True)
class LedgerEntry:
    """One of Ebba's entries on the ledger's left page: the day it is dated and what she wrote."""
    on: MonthDay
    text: str

    @property
    def line(self) -> str:
        return f"{self.on[1]} {MONTHS[self.on[0] - 1]}. {self.text}"


@dataclass(frozen=True)
class Opening:
    """What the opening shows before the first morning: the scene whose lines it reads, Ebba's hand on the ledger's
    left page, the day she walked out, and the jar label shown with its last line."""
    scene: str
    went: MonthDay
    ebba: tuple[LedgerEntry, ...]
    news: str
    blank: int
    label: str
    source: str

    @property
    def unwritten(self) -> tuple[str, ...]:
        """The dated lines after her last entry, each as the ledger shows it: the day she went, then the days after."""
        first = date(2001, *self.went)
        days = (first + timedelta(days=n) for n in range(self.blank))
        return tuple(f"{d.day} {MONTHS[d.month - 1]}." for d in days)


@dataclass(frozen=True)
class Page:
    """A villager's page in the account book, read on their page in the grimoire once they are met: what they trade, and
    Ebba's labels. What the shopkeeper learns of them is written there as entries (`grimoire.json`)."""
    villager: str
    trades: str
    ebba: tuple[str, ...]
    """Ebba's labels for this villager, in her hand; may be empty."""
    source: str
    remedy: str | None = None


@dataclass(frozen=True)
class Book:
    opening: Opening | None = None
    pages: tuple[Page, ...] = ()


EMPTY_BOOK = Book()


def _opening(data: Any, where: str) -> Opening:
    o = obj(data, where, ("scene", "went", "ebba", "news", "blank", "label", "source"))
    ew = at(where, "ebba")
    entries = tuple(LedgerEntry(*_entry(e, f"{ew}[{i}]")) for i, e in enumerate(listed(o["ebba"], ew, 1)))
    return Opening(text(o["scene"], at(where, "scene")), month_day(o["went"], at(where, "went")), entries,
                   text(o["news"], at(where, "news")), count(o["blank"], at(where, "blank"), 1), text(o["label"], at(where, "label")), source(o, where))


def _entry(data: Any, where: str) -> tuple[MonthDay, str]:
    o = obj(data, where, ("on", "text"))
    return month_day(o["on"], at(where, "on")), text(o["text"], at(where, "text"))


def _page(data: Any, where: str) -> Page:
    o = obj(data, where, ("villager", "trades", "ebba", "source"), ("remedy",))
    return Page(text(o["villager"], at(where, "villager")), text(o["trades"], at(where, "trades")),
                texts(o["ebba"], at(where, "ebba")), source(o, where),
                text(o["remedy"], at(where, "remedy")) if "remedy" in o else None)


@faults_as(ContentFormatError)
def book_from_data(data: Any, where: str = "") -> Book:
    o = obj(data, where, ("pages",), ("opening",))
    pw = at(where, "pages")
    pages = tuple(_page(p, f"{pw}[{i}]") for i, p in enumerate(listed(o["pages"], pw)))
    seen: set[str] = set()
    for i, p in enumerate(pages):
        if p.villager in seen:
            raise Fault(f"{pw}[{i}].villager", "duplicate_id")
        seen.add(p.villager)
    opening = _opening(o["opening"], at(where, "opening")) if "opening" in o else None
    return Book(opening, pages)
