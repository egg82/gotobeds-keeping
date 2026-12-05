"""What passes on its own (docs/decisions/days.md, "Every played day is worth playing"): a beat whose `when` does not
hold never comes to the counter (`beat_state.py`), a slot with nothing in it is never offered (`empty.py`), and what a
new day finds past due goes (`dawn.py`)."""
