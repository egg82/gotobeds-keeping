class Refused(Exception):
    """A command the rules cannot honour. `reason` is a stable code the API passes to the page (which pulses, never
    explains: docs/decisions/principles.md, "Every option works as worded, and none is offered twice")."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason
