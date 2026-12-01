"""The shopkeeper's account book (docs/systems.md, "Content loader and checks"): the ledger the opening shows and a page
for each villager. The engine never reads it; the API shows it, and `check_content` checks it against the villagers
and scenes. Format, in `book.json` (an optional content kind, empty when absent):

```
book:     {"opening"?: opening, "pages": [page, ...]}
opening:  {"scene": scene id (its lines are the opening's, read after the player signs the ledger),
           "ebba": [str, ...] (at least 1; Ebba's last entries, in her hand on the ledger's left page),
           "label": str (one of her jar labels, shown with the opening's last line), "source"}
page:     {"villager": id, "trades": str (what they trade in kind), "history": [str, ...] (at least 1; the
           shopkeeper's entries), "ebba": [str, ...] (Ebba's labels for them, in her hand), "source"}
```

A second page for one villager is `duplicate_id` at `pages[i].villager`. Every string is display text only."""

from dataclasses import dataclass
from typing import Any

from ..fields import Fault, at, faults_as, listed, obj, text, texts
from .error import ContentFormatError, source


@dataclass(frozen=True)
class Opening:
    """What the opening shows before the first morning: the scene whose lines it reads, Ebba's hand on the ledger's
    left page, and the jar label shown with its last line."""
    scene: str
    ebba: tuple[str, ...]
    label: str
    source: str


@dataclass(frozen=True)
class Page:
    """A villager's page in the account book, shown beside them the first time they come to the counter in a save."""
    villager: str
    trades: str
    history: tuple[str, ...]
    ebba: tuple[str, ...]
    """Ebba's labels for this villager, in her hand; may be empty."""
    source: str


@dataclass(frozen=True)
class Book:
    opening: Opening | None = None
    pages: tuple[Page, ...] = ()


EMPTY_BOOK = Book()


def _opening(data: Any, where: str) -> Opening:
    o = obj(data, where, ("scene", "ebba", "label", "source"))
    return Opening(text(o["scene"], at(where, "scene")), texts(o["ebba"], at(where, "ebba"), 1),
                   text(o["label"], at(where, "label")), source(o, where))


def _page(data: Any, where: str) -> Page:
    o = obj(data, where, ("villager", "trades", "history", "ebba", "source"))
    return Page(text(o["villager"], at(where, "villager")), text(o["trades"], at(where, "trades")),
                texts(o["history"], at(where, "history"), 1), texts(o["ebba"], at(where, "ebba")), source(o, where))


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
