"""Monitor histories for tests, in an SQLite file."""
from history_store import HistoryStore
from value_history import ValueHistory

VALUES = "SELECT device_id, item, at_ms, coalesce(text, number) AS value FROM value_log"


def open_history(path, older=""):
    return ValueHistory(HistoryStore(str(path), f"{path}.waiting"), older)


def held(history, catalog, start, end, step=10):
    """The node sees the same from start to end, as it does while it runs."""
    for now in [*range(start, end, step), end]:
        history.observe_catalog(catalog, now=now)
