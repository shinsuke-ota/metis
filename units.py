"""Units for the monitor history: numbers are kept in units without a prefix (V, A, Hz, B/s).

Which unit a device's numbers have is said by its plugin, in devices/<name>/readings.py:

    UNITS = {"amaneq/channels/{}/rate": "Hz",       # the unit of the monitor value
             "x/pressure": (0.25, "Pa"),            # a raw number: how much one step is
             "iseg/.../value": "./unit"}            # the unit is in the item beside it (../ one level up)

Monitor values, and what is drawn or calculated from them now, stay as the device gave them.
Items without a rule are kept as they are and have no unit.
"""
from bisect import bisect_right
from functools import lru_cache
from posixpath import normpath

PREFIXES = {"f": -15, "p": -12, "n": -9, "µ": -6, "μ": -6, "u": -6, "m": -3, "c": -2, "h": 2, "k": 3, "M": 6, "G": 9,
            "T": 12, "P": 15}
BASES = {"V", "A", "C", "Hz", "s", "W", "Ω", "F", "J", "N", "Pa", "T", "m", "K", "eV", "Bq", "Gy", "Sv", "B", "bar"}


@lru_cache(maxsize=1024)
def base(unit):
    """(power of ten, unit without a prefix). A unit that is not known stays as it is."""
    first, slash, rest = unit.partition("/")
    if first not in BASES and first[:1] in PREFIXES and first[1:] in BASES:
        return PREFIXES[first[0]], first[1:] + slash + rest
    return 0, unit


def shift(value, power):
    """value x 10^power; dividing by a whole number keeps 1.5 nA at 1.5e-09."""
    return value * 10 ** power if power >= 0 else value / 10 ** -power


def from_base(value, unit):
    """A number of the history in the unit it is shown in."""
    return None if value is None else shift(value, -base(unit)[0])


@lru_cache(maxsize=2**17)
def rule(item):
    """What a plugin says about the unit of an item, or None."""
    from devices.readings import unit_rules  # which imports the plugins, and those may use the history
    return unit_rules(item)


def beside(item):
    """The item that has the unit of this one, or None."""
    found = rule(item)
    return normpath(f"{item}/../{found}") if isinstance(found, str) and found.startswith(".") else None


def convert(item, value, unit=None):
    """(value, unit) for the history. unit: what the item beside it says, if that has it."""
    found = rule(item)
    if found is None or value is None:
        return value, ""
    factor, said = found if isinstance(found, tuple) else (1, unit if found.startswith(".") else found)
    if not isinstance(said, str) or not said:
        return value, ""
    try:
        number = float(value)
    except ValueError:
        return value, ""
    power, said = base(said)
    return (shift(number * factor, power) if factor != 1 or power else number), said


def convert_all(values):
    """({item: value}, {item: unit}) of all items of a device."""
    found, units = {}, {}
    for item, value in values.items():
        other = beside(item)
        found[item], unit = convert(item, value, values.get(other) if other else None)
        if unit:
            units[item] = unit
    return found, units


class Past:
    """Converts rows that were written without a unit. said: [(at, text)] of the item beside, in order."""

    def __init__(self, item, said=()):
        self.item, self.times, self.texts = item, [at for at, _ in said], [text for _, text in said]

    def __call__(self, at, value):
        index = bisect_right(self.times, at)
        return convert(self.item, value, self.texts[index - 1] if index else None)
