"""Where a visit's opening or request line was authored. The parser flattens a line's variants in just before it
(`engine/content/kinds/gated_lines.py`), so a flat position is not the one a writer can find in the data."""


def line_at(field: str, before: tuple[tuple[int, ...], ...], j: int) -> str:
    """`<field>[a]`, or `<field>[a].variants[k]` for a variant, for the line at flat position `j` of an opening or
    request whose earlier group members are `before` (`Visit.opening_before`, `Visit.request_before`)."""
    authored = sum(1 for i in range(j) if not _variant(before, i))
    return f"{field}[{authored}].variants[{len(before[j])}]" if _variant(before, j) else f"{field}[{authored}]"


def _variant(before: tuple[tuple[int, ...], ...], i: int) -> bool:
    return i + 1 < len(before) and i in before[i + 1]
