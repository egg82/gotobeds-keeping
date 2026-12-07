"""The shop's line when paying years crosses a band of the years spent (docs/decisions/workings.md, "Paying years shows on
the body"), as content: which line the tie-off of a keeping, renewal or calling back says for each band, keyed on the band
name, never on text. Format, in `workings/years_marks.json` (an optional content kind; without it nothing is said):

```
years_marks: {band: line id, ...}
```

Each key is a band of `YEARS_BANDS` but the first, and every such band has one line (`content/years_marks/checks.py`)."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from ...fields import at, faults_as, mapping, text
from ..error import ContentFormatError


@faults_as(ContentFormatError)
def years_marks_from_data(data: Any, where: str = "years_marks") -> Mapping[str, str]:
    """`{band: line id}`, each line id a non-empty string."""
    return MappingProxyType({k: text(v, at(where, k)) for k, v in mapping(data, where).items()})
