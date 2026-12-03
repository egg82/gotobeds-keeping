"""The shipped content with the front room's ordinary customers left out, for tests that read which story beats come
to the counter: the customers come after a slot's story beats and are drawn by the seed, and their own tests are
`tests/engine_contract/test_customers.py` and `tests/content/customers/test_shipped.py`."""
from dataclasses import replace

from gotobeds_app.content import Library
from gotobeds_app.engine import World


def story_library(lib: Library) -> Library:
    return replace(lib, content=replace(lib.content, customers=None))


def story_world(lib: Library) -> World:
    return story_library(lib).world()
