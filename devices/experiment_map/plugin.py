"""Name channels and experiments: which recorded item a name stands for since when, and when an experiment ran."""
import asyncio
from datetime import datetime

import operation_log
from channel_names import KEEP, ms
from devices.base import BaseDevice
from history_store import DatabaseError


def text(parameters, key):
    value = parameters.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} を入力してください")
    return value.strip()


def moment(parameters, key, default=None):
    """The time given for key; default when there is none. An explicit null is always None."""
    value = parameters.get(key, default)
    if value is None or value is default:
        return value
    if not isinstance(value, str):
        raise ValueError(f"{key} は日時の文字列にしてください")
    value = datetime.fromisoformat(value)
    if value.tzinfo is None:
        raise ValueError("日時にはタイムゾーンが必要です")
    return value


class ExperimentMapDevice(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.history = lambda: None
        self.device_id = ""

    def bind_value_history(self, provider):
        self.history = provider

    def observe(self, catalog, own_id):
        self.device_id = own_id

    def monitors(self):
        return {}

    async def operate(self, name, parameters):
        history = self.history()
        if history is None:
            raise ValueError("このノードの設定画面で監視履歴の保存先を指定してください")
        names = history.names
        try:
            if name == "items":
                return await asyncio.to_thread(names.items, text(parameters, "device_id"))
            if name == "assign":
                await asyncio.to_thread(names.assign, *(text(parameters, key) for key in (
                    "logical_channel", "device_id", "item")), moment(parameters, "valid_from"))
            elif name == "add_experiment":
                await asyncio.to_thread(names.add_experiment, text(parameters, "experiment_id"),
                                        moment(parameters, "valid_from"), moment(parameters, "valid_until"),
                                        parameters.get("alone", True) is not False)
            elif name in ("change_experiment", "change_channels", "delete_experiment", "delete_channels"):
                table, key = ("experiment", "experiment_id") if name.endswith("experiment") else (
                    "channel_map", "logical_channel")
                periods = parameters.get("periods")
                if not isinstance(periods, list) or not periods or not all(isinstance(one, dict) for one in periods):
                    raise ValueError("期間を指定してください")
                remove = name.startswith("delete")
                start, end = (KEEP, KEEP) if remove else (
                    moment(parameters, "new_valid_from", KEEP), moment(parameters, "new_valid_until", KEEP))
                old = [(text(one, key), moment(one, "valid_from")) for one in periods]
                if start is None or any(since is None for _, since in old):
                    raise ValueError("開始日時を入力してください")
                before = await asyncio.to_thread(names.listing) if remove else {}
                await asyncio.to_thread(names.change_periods, table, [(one, since, start, end) for one, since in old],
                                        remove)
                if remove:  # in full, whatever the request told of them, so that they can be registered again
                    gone = [row for row in before["experiments" if table == "experiment" else "channels"]
                            if (row[key], ms(datetime.fromisoformat(row["valid_from"]))) in
                            [(one, ms(since)) for one, since in old]]
                    await asyncio.to_thread(operation_log.record, "action", self.device_id or "experiment_map",
                                            name, {"deleted": gone})
            elif name != "list":
                raise ValueError("未対応の操作です")
            return await asyncio.to_thread(names.listing)
        except DatabaseError as error:
            raise ConnectionError("監視履歴のデータベースを読み書きできません") from error


def create_device():
    return ExperimentMapDevice()


create_device.management_plugin = True
