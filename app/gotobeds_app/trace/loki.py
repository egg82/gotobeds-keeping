"""A save's page events, read back from Loki: the `page.event` lines the api wrote for it (`trace/events.py`)."""

import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from pydantic import BaseModel, ValidationError

from .events import EVENT

SELECTOR = '{namespace="gotobeds", container="api"}'
"""The api pods' stdout as Alloy ships it: the namespace and container labels every pod's lines carry."""

LIMIT = 5000
"""Loki's most lines per query (`max_entries_limit_per_query`); a full page is followed by the next."""

WINDOW = timedelta(days=30)
"""Loki's longest range per query (`max_query_length`, 30d1h)."""

_PAIR = re.compile(r'([A-Za-z_][\w.]*)=("(?:[^"\\]|\\.)*"|\S*)')
_HEAD = ("ts", "level", "logger", "event")


class LokiUnreachable(Exception):
    pass


@dataclass(frozen=True)
class PageLine:
    at: datetime
    """When the api logged it: the `ts` the line carries."""
    fields: dict[str, str]
    """Every field after the event name, in the line's order."""
    raw: str


def query_for(save_id: int) -> str:
    return f'{SELECTOR} |= "event={EVENT} " |~ " save={save_id}( |$)"'


def parse_pairs(line: str) -> dict[str, str]:
    """A logfmt line's fields, unquoted."""
    return {k: _unquote(v) for k, v in _PAIR.findall(line)}


def parse(line: str) -> PageLine | None:
    """One logfmt line as a page event; None for any other line."""
    pairs = parse_pairs(line)
    if pairs.get("event") != EVENT or "ts" not in pairs:
        return None
    at = datetime.fromisoformat(pairs["ts"].replace("Z", "+00:00"))
    return PageLine(at, {k: v for k, v in pairs.items() if k not in _HEAD}, line)


def _unquote(v: str) -> str:
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return re.sub(r"\\(.)", r"\1", v[1:-1])
    return v


class _Stream(BaseModel):
    values: list[tuple[str, str]]


class _Data(BaseModel):
    result: list[_Stream]


class _Answer(BaseModel):
    """The parts of a query_range answer the reader reads; the rest is ignored."""
    data: _Data


def lines_of(response: object) -> list[tuple[int, str]]:
    """A query_range answer's lines as (nanoseconds, line), every stream's together."""
    try:
        answer = _Answer.model_validate(response)
    except ValidationError as ex:
        raise LokiUnreachable(f"an answer not shaped as Loki's: {ex.error_count()} errors") from ex
    return sorted((int(ns), line) for stream in answer.data.result for ns, line in stream.values)


def _windows(start: datetime, end: datetime) -> Iterator[tuple[datetime, datetime]]:
    while start < end:
        yield start, min(start + WINDOW, end)
        start += WINDOW


def _get(base: str, params: dict[str, str]) -> object:
    url = f"{base.rstrip('/')}/loki/api/v1/query_range?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=30) as answer:
            found: object = json.load(answer)
            return found
    except (urllib.error.URLError, TimeoutError, ValueError) as ex:
        raise LokiUnreachable(f"{base}: {ex}") from ex


def _ns(at: datetime) -> int:
    return int(at.timestamp() * 1_000_000_000)


def raw_lines(bases: Sequence[str], query: str, start: datetime, end: datetime) -> list[str]:
    """Every line `query` matches between `start` and `end` at any of `bases`, once each, in time order. A full page
    resumes at its last line's time, read again and deduplicated, so a line sharing that time is not skipped; a full
    page all at one time cannot be paged past, so the rest of that time is skipped and said on stderr."""
    raw: dict[str, int] = {}
    for base in bases:
        for lo, hi in _windows(start, end):
            cursor, stop = _ns(lo), _ns(hi)
            while cursor < stop:
                found = lines_of(_get(base, {"query": query, "start": str(cursor), "end": str(stop),
                                             "limit": str(LIMIT), "direction": "forward"}))
                raw.update({line: ns for ns, line in found})
                if len(found) < LIMIT:
                    break
                cursor = found[-1][0]
                if found[0][0] == cursor:
                    print(f"{base}: {LIMIT} lines share one time ({cursor} ns); any more at that time are skipped",
                          file=sys.stderr)
                    cursor += 1
    return sorted(raw, key=raw.__getitem__)


def fetch(bases: Sequence[str], save_id: int, start: datetime, end: datetime) -> list[PageLine]:
    """Every page event of `save_id` logged between `start` and `end` at any of `bases`, in time order."""
    parsed = (parse(line) for line in raw_lines(bases, query_for(save_id), start, end))
    return sorted((p for p in parsed if p is not None), key=lambda p: p.at)
