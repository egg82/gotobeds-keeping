"""Save checkpoints: the state a save's log gave, stored at a format, read by every later build (saves/interface.py,
`Stored.snapshot`). Rows only: what a load starts from is `saves.with_commands`, and only `saves.append` writes one."""

from dataclasses import dataclass

from sqlalchemy import ColumnElement, and_, or_
from sqlalchemy.dialects.postgresql import Insert
from sqlalchemy.dialects.postgresql import insert as upsert

from .tables import save_checkpoints

Json = dict[str, object]


@dataclass(frozen=True)
class CheckpointRecord:
    format: int
    """The state's stored form, the engine's FORMAT when it was written."""
    rules: str
    """The package digest of the build that wrote it."""
    state: Json


def written(save_id: int, position: int, release: int, checkpoint: CheckpointRecord) -> Insert:
    """The statement that makes `checkpoint`, at `position`, the save's checkpoint, forward only: it replaces one at an
    earlier position, or at the same position and an older format, and never one at a newer format."""
    new = upsert(save_checkpoints).values(save_id=save_id, position=position, format=checkpoint.format, rules=checkpoint.rules,
                                          release=release, state=checkpoint.state)
    return new.on_conflict_do_update(
        index_elements=[save_checkpoints.c.save_id],
        set_={"position": new.excluded.position, "format": new.excluded.format, "rules": new.excluded.rules,
              "release": new.excluded.release, "state": new.excluded.state},
        where=forward(new.excluded.position, new.excluded.format))


def forward(position: ColumnElement[int], fmt: ColumnElement[int]) -> ColumnElement[bool]:
    """A checkpoint at `position` and `fmt` moves the stored one forward."""
    held = save_checkpoints.c
    return and_(held.format <= fmt, or_(held.position < position, and_(held.position == position, held.format < fmt)))
