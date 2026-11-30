"""Game content as data files, read at load (docs/systems.md, "Content loader and checks"). Only the calendar so far;
the general loader grows around it. Loading does the I/O, so the engine stays pure: it gets the parsed value."""

from .calendar import load_calendar

__all__ = ["load_calendar"]
