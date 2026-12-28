"""Calculated values: numbers worked out from the values of any device this node can see.

A management plugin, normally on the root node. Each value has a formula (see formula.py); an
integral adds up its formula over time instead of showing it. Results are published as ordinary
monitor values, so the summary page, graphs, the history and other plugins can all read them.
A value that cannot be calculated is None with the reason in ``error``, never 0 or an old value.
"""
import re
from datetime import datetime, timezone
from time import monotonic, time

from devices.base import BaseDevice, DeviceStatus
from devices.readings import Readings, Unavailable
from devices.summary import engineering

from .formula import FUNCTIONS, Formula

MAX_VALUES = 200
MIN_INTERVAL = 0.5  # observe() also runs whenever a child node sends values
MAX_STEP = 5.0  # a longer pause between two looks counts as missing, not as a constant value
SAVE_INTERVAL = 10.0
FIELDS = {"id", "label", "unit", "expr", "integral", "while_expr", "reset_expr"}
# Full scales of the current integrator BIC1000C in nA, by the number its four range lines give.
BIC1000C_RANGES = (2, 6, 20, 60, 200, 600, 2e3, 6e3, 2e4, 6e4, 2e5, 6e5, 2e6, 6e6, 2e7)


def iso(moment=None):
    return datetime.fromtimestamp(time() if moment is None else moment, timezone.utc).isoformat(timespec="seconds")


def beam_current(device_id, range_channels, rate_channel, nestdaq=""):
    """Beam current and charge from a BIC1000C counted by an AMANEQ scaler.

    The range lines are active low. The integrator gives 1 kHz at full scale, so the current is
    rate (kHz) x range; everything is in nA, whatever the range.
    """
    lines = " + ".join(f"{1 << bit} * (rate({device_id!r}, {channel}) > 0)"
                       for bit, channel in enumerate(range_channels))
    scales = ", ".join(f"{value:.0f}" for value in BIC1000C_RANGES)
    return [
        {"id": "beam_range", "label": "ビーム電流のレンジ", "unit": "nA", "expr": f"pick(15 - ({lines}), {scales})"},
        {"id": "beam_current", "label": "ビーム電流", "unit": "nA",
         "expr": f"rate({device_id!r}, {rate_channel}) / 1000 * beam_range"},
        {"id": "beam_charge", "label": "積算電荷", "unit": "nC", "expr": "beam_current", "integral": True,
         "while_expr": f"running({nestdaq!r})" if nestdaq else "",
         "reset_expr": f"run_number({nestdaq!r})" if nestdaq else ""},
    ]


class CalculatedValuesDevice(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.definitions = []
        self.formulas = {}  # (ID, field) -> Formula
        self.sums = {}  # ID of an integral -> {"total", "since", "missing", "marker", "previous"}
        self.items = []
        self.catalog = {}
        self.own_id = ""
        self.last = None  # monotonic time of the last look
        self.saved = monotonic()
        self.save_settings = None

    # ----- settings -----

    def settings(self):
        return {"values": self.definitions, "sums": self.sums, "saved_at": time()}

    def restore_settings(self, settings):
        self.use(settings.get("values") or [])
        self.sums = {key: value for key, value in (settings.get("sums") or {}).items() if key in self.sums}
        away = max(0.0, time() - settings.get("saved_at", time()))
        for state in self.sums.values():
            if state.get("counting"):  # what flowed while the node was down is not known
                state["missing"] += away
        self.use(self.definitions)

    def bind_settings_saver(self, save):
        self.save_settings = save

    async def close(self):
        self.store()

    def store(self):
        self.saved = monotonic()
        if self.save_settings and self.sums:
            self.save_settings()

    @staticmethod
    def new_sum():
        return {"total": 0.0, "since": time(), "missing": 0.0, "marker": None, "previous": None, "counting": False}

    @staticmethod
    def check(entry):
        if not isinstance(entry, dict) or not set(entry) <= FIELDS:
            raise ValueError("計算値の形式が正しくありません")
        entry = {"label": "", "unit": "", "expr": "", "integral": False, "while_expr": "", "reset_expr": "", **entry}
        for key, limit in (("id", 40), ("label", 60), ("unit", 20), ("expr", 2000), ("while_expr", 2000),
                           ("reset_expr", 2000)):
            if not isinstance(entry.get(key), str) or len(entry[key].strip()) > limit:
                raise ValueError(f"{key} は {limit} 文字以内の文字列にしてください")
            entry[key] = entry[key].strip()
        if not re.fullmatch(r"[a-z][a-z0-9_]*", entry["id"]) or entry["id"] in {*FUNCTIONS, "pick", "and", "or", "not"}:
            raise ValueError("ID は英小文字で始まる、英小文字・数字・_ の名前にしてください")
        entry["label"] = entry["label"] or entry["id"]
        entry["integral"] = bool(entry["integral"])
        if not entry["integral"]:
            entry["while_expr"] = entry["reset_expr"] = ""
        return entry

    def use(self, values):
        """Check a complete list of definitions, then switch to it."""
        if not isinstance(values, list) or len(values) > MAX_VALUES:
            raise ValueError(f"計算値は {MAX_VALUES} 個までです")
        definitions = [self.check(entry) for entry in values]
        known = {entry["id"] for entry in definitions}
        if len(known) != len(definitions):
            raise ValueError("同じ ID の計算値があります")
        formulas, uses = {}, {}
        for entry in definitions:
            for key in ("expr", "while_expr", "reset_expr"):
                if entry[key] or key == "expr":
                    try:
                        formulas[entry["id"], key] = formula = Formula(entry[key])
                    except ValueError as error:
                        raise ValueError(f"{entry['label']}：{error}") from None
                    if formula.names - known:
                        raise ValueError(f"{entry['label']}：{'、'.join(sorted(formula.names - known))} という計算値はありません")
                    uses.setdefault(entry["id"], set()).update(formula.names)
        settled = set()
        while len(settled) < len(uses):
            ready = {name for name, names in uses.items() if name not in settled and names <= settled}
            if not ready:
                raise ValueError(f"互いに参照し合っている計算値があります：{'、'.join(sorted(set(uses) - settled))}")
            settled |= ready
        self.definitions, self.formulas = definitions, formulas
        self.sums = {entry["id"]: self.sums.get(entry["id"]) or self.new_sum()
                     for entry in definitions if entry["integral"]}

    # ----- operations -----

    def put(self, entries):
        """Replace the values with these IDs, keeping their places and sums, and add the others."""
        new = {entry.get("id"): entry for entry in entries}
        merged = [new.pop(entry["id"], entry) for entry in self.definitions]
        self.use([*merged, *new.values()])

    async def operate(self, name, parameters):
        if name == "save_value":
            self.put([parameters])
        elif name == "delete_value":
            if parameters.get("id") not in {entry["id"] for entry in self.definitions}:
                raise ValueError("その計算値はありません")
            self.use([entry for entry in self.definitions if entry["id"] != parameters["id"]])
        elif name == "reset_integral":
            if parameters.get("id") not in self.sums:
                raise ValueError("その積算値はありません")
            self.restart(parameters["id"])
        elif name == "add_beam_current":
            channels = [*parameters["range_channels"], parameters["rate_channel"]]
            if len(channels) != 5 or not all(type(c) is int and 0 <= c <= 127 for c in channels):
                raise ValueError("ch はレンジ信号4本と CI Rate の1本を、0〜127 で指定してください")
            self.put(beam_current(parameters["device_id"], channels[:4], channels[4], parameters.get("nestdaq") or ""))
        elif name == "try_formula":
            formula = Formula(str(parameters.get("expr", "")))
            unknown = formula.names - {entry["id"] for entry in self.definitions}
            if unknown:
                raise ValueError(f"{'、'.join(sorted(unknown))} という計算値はありません")
            try:
                value = formula.evaluate(Readings(self.catalog).value, self.current)
                return {"value": value, "error": ""}
            except Unavailable as error:
                return {"value": None, "error": str(error)}
        else:
            raise ValueError("unsupported operation")
        self.calculate(0.0)
        return {"values": self.definitions}

    # ----- calculation -----

    def current(self, name):
        item = next((item for item in self.items if item["id"] == name), None)
        if item is None or item["value"] is None:
            raise Unavailable(f"{name} が計算できていません")
        return item["value"]

    def restart(self, name):
        state = self.sums[name]
        previous = {"value": state["total"], "since": iso(state["since"]), "until": iso(),
                    "missing_seconds": round(state["missing"])}
        self.sums[name] = {**self.new_sum(), "marker": state["marker"], "previous": previous}

    def observe(self, catalog, own_id):
        now = monotonic()
        if self.last is not None and now - self.last < MIN_INTERVAL:
            return
        elapsed = 0.0 if self.last is None else now - self.last
        self.last = now
        self.own_id = own_id
        # Values from here refer to each other by name, so leave out what this plugin itself published.
        self.catalog = {key: info for key, info in catalog.items() if key != own_id}
        self.calculate(elapsed)
        if now - self.saved >= SAVE_INTERVAL:
            self.store()

    def calculate(self, elapsed):
        readings, results = Readings(self.catalog), {}
        entries = {entry["id"]: entry for entry in self.definitions}

        def run(name, key):
            try:
                return self.formulas[name, key].evaluate(readings.value, value), ""
            except Unavailable as error:
                return None, str(error)

        def value(name):
            if name not in results:
                results[name] = self.add_up(name, run, elapsed) if entries[name]["integral"] else run(name, "expr")
            result, error = results[name]
            if result is None:
                raise Unavailable(f"{entries[name]['label']}：{error}")
            return result

        at, items = iso(), []
        for name, entry in entries.items():
            try:
                result, error = value(name), results[name][1]
            except Unavailable:
                result, error = results[name]
            item = {**entry, "value": result, "text": engineering(result, entry["unit"]), "at": at, "error": error}
            if entry["integral"]:
                state = self.sums[name]
                item.update(since=iso(state["since"]), missing_seconds=round(state["missing"]),
                            counting=state["counting"], previous=state["previous"] and {
                                **state["previous"], "text": engineering(state["previous"]["value"], entry["unit"])})
            items.append(item)
        self.items = items

    def add_up(self, name, run, elapsed):
        """Add the time since the last look. The sum so far stays valid while its input is missing."""
        unsure = ""
        if (name, "reset_expr") in self.formulas:
            marker, unsure = run(name, "reset_expr")
            if marker is not None:
                if self.sums[name]["marker"] not in (None, marker):
                    self.restart(name)
                self.sums[name]["marker"] = marker
        state = self.sums[name]
        active, error = run(name, "while_expr") if (name, "while_expr") in self.formulas else (1, "")
        rate = None
        if active:
            rate, error = run(name, "expr")
            if unsure:  # what flows now may belong after a reset that cannot be seen yet
                rate, error = None, unsure
        # Not knowing whether to count is a gap too, unless counting had already stopped.
        state["counting"] = bool(active) or active is None and state["counting"]
        if state["counting"]:
            if rate is None or elapsed > MAX_STEP:
                state["missing"] += elapsed
            else:
                state["total"] += rate * elapsed
        return state["total"], error and f"積算を止めています：{error}"

    # ----- monitor -----

    def monitors(self):
        return {"values": {"device_id": self.own_id, "items": self.items}}

    def monitor_samples(self):
        return [{"namespace": "calculated", "source_key": item["id"], "metric": "value", "unit": item["unit"],
                 "value": item["value"], "acquired_at": item["at"], "time_source": "node"}
                for item in self.items if item["value"] is not None]

    def status(self):
        # A missing input already shows at the device it comes from; reporting it here too would mail twice.
        return DeviceStatus.HEALTHY if self.definitions else DeviceStatus.UNDEFINED


def create_device():
    return CalculatedValuesDevice()


create_device.management_plugin = True
