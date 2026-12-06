"""The shipped content with the front room's ordinary customers left out, for tests that read which story beats come
to the counter: the customers come after a slot's story beats and are drawn by the seed, and their own tests are
`tests/engine_contract/test_customers.py` and `tests/content/customers/test_shipped.py`."""
from collections.abc import Collection
from dataclasses import replace

from gotobeds_app.content import Library
from gotobeds_app.engine import World


def apart_from(lib: Library, apart: Collection[str]) -> Library:
    """`lib` without the beats in `apart` in any slot: a beat another test owns that shares a slot with the one this test
    is about."""
    days = replace(lib.content.days, played=tuple(
        replace(d, beats={s: tuple(b for b in beats if b not in apart) for s, beats in d.beats.items()}) for d in lib.content.days.played))
    return replace(lib, content=replace(lib.content, days=days))


def story_library(lib: Library, apart: Collection[str] = ()) -> Library:
    """`lib` without its ordinary customers, and without the beats in `apart` (`apart_from`)."""
    shown = apart_from(lib, apart)
    return replace(shown, content=replace(shown.content, customers=None))


def story_world(lib: Library, apart: Collection[str] = ()) -> World:
    return story_library(lib, apart).world()
