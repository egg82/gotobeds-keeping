"""The one name a span fill uses for a villager."""

from ..model_content import Content


def called_name(content: Content, villager_id: str) -> str:
    """What a name fill (`visitor`, `who`, `other`) says for the villager: their `called` when set, else the first word of
    their `name`."""
    v = next(v for v in content.villagers if v.id == villager_id)
    return v.called or v.name.split(" ")[0]
