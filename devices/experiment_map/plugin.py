"""Name an experiment's channels: which recorded item each one stands for, and since when."""
import asyncio
import sqlite3
from datetime import datetime

from devices.base import BaseDevice

FIELDS = {"items": ("device_id",),
          "assign": ("experiment_id", "logical_channel", "device_id", "item", "valid_from"),
          "move_start": ("experiment_id", "logical_channel", "valid_from", "new_valid_from")}


class ExperimentMapDevice(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.history = lambda: None

    def bind_value_history(self, provider):
        self.history = provider

    def monitors(self):
        return {}

    async def operate(self, name, parameters):
        history = self.history()
        if history is None:
            raise ValueError("このノードの設定画面で監視履歴の SQLite ファイルを指定してください")
        try:
            if name == "list":
                return await asyncio.to_thread(history.assignments)
            if name not in FIELDS:
                raise ValueError("未対応の操作です")
            fields = []
            for key in FIELDS[name]:
                value = parameters.get(key)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{key} を入力してください")
                value = value.strip()
                if key in ("valid_from", "new_valid_from"):
                    value = datetime.fromisoformat(value)
                    if value.tzinfo is None:
                        raise ValueError("開始日時にはタイムゾーンが必要です")
                fields.append(value)
            if name == "items":
                return await asyncio.to_thread(history.items, *fields)
            await asyncio.to_thread(history.assign if name == "assign" else history.move_start, *fields)
            return await asyncio.to_thread(history.assignments)
        except sqlite3.Error as error:
            raise ConnectionError("監視履歴の SQLite を読み書きできません") from error


def create_device():
    return ExperimentMapDevice()


create_device.management_plugin = True
