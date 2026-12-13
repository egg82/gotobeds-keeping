class Refused(Exception):
    """A command the rules cannot honour. `reason` is a stable code the API passes to the page (which pulses, never
    explains: docs/decisions/principles.md, "Every option works as worded, and none is offered twice")."""

    def __init__(self, reason: str, line: str | None = None, allows: tuple[str, ...] | None = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.line = line
        """The id of a line the asker says for this refusal (a daylight form's miss), or None; the API shows it."""
        self.allows = allows
        """For a refused name, what the rules let it hold besides letters; the API shows it. None for every other refusal."""
