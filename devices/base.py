"""Common interface for device plugins."""
import json
from abc import ABC, abstractmethod
from enum import Enum
from pathlib import Path


class DeviceStatus(str, Enum):
    UNDEFINED = "undefined"
    UNKNOWN = "unknown"
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"


class BaseDevice(ABC):
    def __init__(self, plugin_file: str):
        root = Path(plugin_file).resolve().parent
        self.manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        entry = self.manifest["entry"]
        self.assets = {entry: (root / "dist" / entry).read_text(encoding="utf-8")}

    @abstractmethod
    async def operate(self, name, parameters):
        """Execute a device operation and return its result."""

    def config_changes(self, parameters):
        """Split write_config parameters into (device items, items by channel), refusing undeclared ones.

        The items a plugin offers for bulk configuration are declared once, as the JSON schema of its
        write_config operation. See devices/_template/README.md.
        """
        schema = self.manifest["operations"]["write_config"]["parameters"]["properties"]
        if not isinstance(parameters, dict) or not parameters or parameters.keys() - schema.keys():
            raise ValueError("device か channels に設定する項目を指定してください")

        def check(values, declared, where=""):
            if not isinstance(values, dict):
                raise ValueError(f"{where}項目名と値の組で指定してください")
            for name in values:
                if name not in declared:
                    raise ValueError(f"{where}{name} という設定項目はありません")
                if declared[name].get("readOnly"):
                    raise ValueError(f"{where}{name} は照合だけの項目なので書けません")
            return values

        device = check(parameters.get("device", {}), schema.get("device", {}).get("properties", {}))
        channels = parameters.get("channels", {})
        if not isinstance(channels, dict):
            raise ValueError("channels はチャンネルごとの設定で指定してください")
        for channel, values in channels.items():
            check(values, schema["channels"]["additionalProperties"]["properties"], f"{channel}: ")
        return device, channels

    @abstractmethod
    def monitors(self):
        """Return the current monitor values by name."""

    def read_times(self):
        """When values were read from the device: {item or group of items: time.time()}.

        For values that come from hardware or another program, e.g. {"iseg/modules": 1700000000.5}. The name is
        the path in monitors(); the longest one that fits counts for an item. Leave a time as it is while reading
        fails, so that "still the same" and "not read" can be told apart. All other values count as read
        whenever the node asks for monitors().
        """
        return {}

    def history_kinds(self):
        """How the monitor history keeps values: {path in monitors(): kind}, where * stands for any one name.

        "series": a number with a row for every reading; "change": a row when the value changes, for settings
        and states; "off": not kept. The longest path that fits counts, "off" always. Without a path, numbers
        are "series" and everything else is "change".
        """
        return {}

    def status(self) -> DeviceStatus:
        """Return the current device status if the plugin defines one."""
        return DeviceStatus.UNDEFINED
