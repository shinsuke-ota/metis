"""Four-channel RPH-034 control and monitoring."""
import asyncio
from ipaddress import IPv4Address
from time import time

from devices.base import BaseDevice, DeviceStatus
from .rbcp import (CURRENT_LIMIT, KILL, KILL_ALL, RAMP, REMOTE, SET_VOLTAGE,
                   read_channels, read_control, write_register)

# What the supply can give; the limits a person sets for each channel stay within these.
RATINGS = {"voltage_max": 3000, "current_max": 2000}
SETPOINTS = {  # operation: (register, reading, limit, name, unit)
    "set_voltage": (SET_VOLTAGE, "set_voltage", "voltage_max", "設定電圧", "V"),
    "set_current_limit": (CURRENT_LIMIT, "current_limit", "current_max", "電流上限", "µA"),
}
CONTROL_OPERATIONS = (*SETPOINTS, "set_ramp", "set_remote", "kill", "release_kill", "off")


class RPH034Device(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.labels = [""] * 4
        self.host = ""
        self.port = 4660
        self.limits = [dict.fromkeys(RATINGS) for _ in range(4)]
        self.readings = []
        self.control = None
        self.control_error = ""
        self.read_at = None
        self.error = ""
        self.task = None
        self.lock = asyncio.Lock()

    def settings(self):
        return {"labels": self.labels, "host": self.host, "port": self.port, "limits": self.limits}

    def restore_settings(self, settings):
        self.labels = settings.get("labels", self.labels)
        self.host = settings.get("host", self.host)
        self.port = settings.get("port", self.port)
        self.limits = settings.get("limits", self.limits)

    def tick(self):
        if self.host and (self.task is None or self.task.done()):
            self.task = asyncio.create_task(self.poll())

    async def close(self):
        if self.task is not None:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)

    async def poll(self):
        async with self.lock:
            try:
                await self.read()
            except OSError:
                pass  # kept in self.error

    async def read(self):
        """Read everything now; the caller holds the lock."""
        read_at = time()
        try:
            self.readings = await asyncio.to_thread(read_channels, self.host, self.port)
            self.read_at = read_at
            self.error = ""
        except OSError as exc:
            self.readings, self.control = [], None
            self.error = f"RBCP 読み出し失敗: {exc}"
            raise
        try:
            self.control = await asyncio.to_thread(read_control, self.host, self.port)
            self.control_error = ""
        except OSError as exc:  # the measured values are still good
            self.control = None
            self.control_error = f"リモート・KILL・ランプの読み出し失敗: {exc}"

    async def read_config(self):
        """Current values of the bulk configuration items, read from the supply now."""
        if self.host:
            await self.poll()
        channels = {str(channel): {"label": label} for channel, label in enumerate(self.labels, start=1)}
        for channel, reading in enumerate(self.readings, start=1):
            channels[str(channel)].update({key: reading[key] for key in ("set_voltage", "current_limit")})
        return {"device": {"host": self.host, "port": self.port}, "channels": channels,
                "error": self.error if self.host else "接続先が設定されていません"}

    async def write_config(self, parameters):
        items, channels = self.config_changes(parameters)
        if any(channel not in ("1", "2", "3", "4") for channel in channels):
            raise ValueError("チャンネルは 1〜4 で指定してください")
        if parameters.get("validate"):
            return {"errors": []}
        current = {"host": self.host, "port": self.port}
        if {**current, **items} != current:
            await self.operate("configure", {**current, **items})
        for channel, values in channels.items():
            if "label" in values:
                await self.operate("set_label", {"channel": int(channel), "label": values["label"]})
        return {"written": [*items, *channels]}

    async def operate(self, name, parameters):
        if name == "read_config" and not parameters:
            return await self.read_config()
        if name == "write_config":
            return await self.write_config(parameters)
        if name == "configure":
            host, port = parameters.get("host"), parameters.get("port")
            if not isinstance(host, str) or type(port) is not int or not 1 <= port <= 65535:
                raise ValueError("IPv4 アドレスと 1〜65535 の UDP ポートを指定してください")
            host = host.strip()
            if host:
                host = str(IPv4Address(host))
            async with self.lock:
                if self.host and host != self.host:  # maybe another supply: its limits must be set again
                    self.limits = [dict.fromkeys(RATINGS) for _ in range(4)]
                self.host, self.port = host, port
                self.readings, self.control, self.error, self.control_error = [], None, "", ""
            return self.settings()

        if name in CONTROL_OPERATIONS:
            return await self.command(name, parameters)
        if name == "set_limits":
            return self.set_limits(parameters)
        if name != "set_label":
            raise ValueError("Unsupported RPH-034 operation")
        channel = self.channel(parameters)
        label = parameters.get("label")
        if not isinstance(label, str) or len(label) > 100:
            raise ValueError("表示名は100文字以内で指定してください")
        self.labels[channel - 1] = label.strip()
        return {"label": self.labels[channel - 1]}

    @staticmethod
    def channel(parameters):
        channel = parameters.get("channel")
        if type(channel) is not int or not 1 <= channel <= 4:
            raise ValueError("チャンネルは 1〜4 で指定してください")
        return channel

    def set_limits(self, parameters):
        channel = self.channel(parameters)
        limits = {}
        for key, rating in RATINGS.items():
            value = limits[key] = parameters.get(key)
            if value is not None and (type(value) is not int or not 0 <= value <= rating):
                raise ValueError(f"許容値は 0〜{rating} の整数で指定してください（空欄は未設定）")
        self.limits[channel - 1] = limits
        return limits

    def check_limit(self, channel, operation, value):
        _, _, key, label, unit = SETPOINTS[operation]
        limit = self.limits[channel - 1][key]
        if limit is None:
            raise ValueError(f"CH {channel} の{label}の許容値（{unit}）を先に保存してください")
        if value > limit:
            raise ValueError(f"CH {channel} の{label} {value} {unit} が許容値 {limit} {unit} を超えています")

    def check_outputs(self):
        """Every channel whose voltage could rise must have its setpoints within the limits."""
        for channel, reading in enumerate(self.readings, start=1):
            if reading["set_voltage"]:
                for operation, (_, key, *_) in SETPOINTS.items():
                    self.check_limit(channel, operation, reading[key])

    async def command(self, name, parameters):
        """Check against values read now, write, read back. Never repeated automatically."""
        size, value = 1, parameters.get("value")
        channel = None if name in ("set_remote", "kill", "release_kill") else self.channel(parameters)
        if name == "off":
            name, value = "set_voltage", 0
        if name in SETPOINTS:
            size, rating = 2, RATINGS[SETPOINTS[name][2]]
            if type(value) is not int or not 0 <= value <= rating:
                raise ValueError(f"0〜{rating} の整数で指定してください")
            address = SETPOINTS[name][0] + 2 * (channel - 1)
        elif name == "set_ramp":
            if type(value) is not int or not 1 <= value <= 255:
                raise ValueError("ランプは 1〜255 の整数で指定してください")
            address = RAMP + channel - 1
        elif name == "set_remote":
            if type(value) is not bool:
                raise ValueError("リモート操作は true か false で指定してください")
            address, value = REMOTE, int(value)
        else:
            address, value = KILL, KILL_ALL if name == "kill" else 0

        # Lowering to zero, kill and giving up remote control need nothing but the connection.
        always = name == "kill" or (name in ("set_voltage", "set_remote") and value == 0)
        async with self.lock:
            if not self.host:
                raise ValueError("先に RBCP 接続先を設定してください")
            if not always:
                try:
                    await self.read()
                except OSError as exc:
                    raise ConnectionError(f"現在の値を読めないので、書き込みを中止しました: {exc}") from exc
                if name != "set_remote":
                    if self.control is None:
                        raise ConnectionError(f"書き込みを中止しました。{self.control_error}")
                    if self.control["remote"] != 1:
                        raise ValueError("リモート操作が OFF です。先に ON にしてください")
                if name in SETPOINTS:
                    self.check_limit(channel, name, value)
                    if name == "set_voltage":
                        self.check_limit(channel, "set_current_limit", self.readings[channel - 1]["current_limit"])
                elif name in ("set_remote", "release_kill"):
                    self.check_outputs()
            try:
                await asyncio.to_thread(write_register, self.host, self.port, address, value, size)
            except OSError as exc:
                self.readings, self.control = [], None
                self.error = "書き込みを確認できなかったため、読み直しています"
                raise ConnectionError(f"書き込みを確認できません。実機の表示を確かめてください: {exc}") from exc
            if name in SETPOINTS and self.readings:
                self.readings[channel - 1][SETPOINTS[name][1]] = value
            elif self.control:
                if name == "set_ramp":
                    self.control["ramps"][channel - 1] = value
                elif name not in SETPOINTS:
                    self.control["remote" if name == "set_remote" else "kill"] = value
        return {SETPOINTS[name][1] if name in SETPOINTS else name: value}

    def history_kinds(self):
        return {
            "rph034": "change", "rph034/channels/*/voltage": "series", "rph034/channels/*/current": "series"}

    def monitors(self):
        control = self.control or {"remote": None, "kill": None, "ramps": [None] * 4}
        output = False if control["kill"] == KILL_ALL else None
        return {"rph034": {
            "online": bool(self.readings), "host": self.host, "port": self.port, "error": self.error,
            "remote": control["remote"], "kill": control["kill"], "control_error": self.control_error,
            "channels": [
                {"channel": channel, "label": label, "output": output, "ramp": control["ramps"][channel - 1],
                 **self.limits[channel - 1], **(self.readings[channel - 1] if self.readings else {})}
                for channel, label in enumerate(self.labels, start=1)
            ],
        }}

    def read_times(self):
        return {} if self.read_at is None else {"rph034/channels": self.read_at}

    def status(self):
        return DeviceStatus.HEALTHY if self.readings else DeviceStatus.UNKNOWN


def create_device():
    return RPH034Device()
