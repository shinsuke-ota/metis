"""Name an experiment's channels: which recorded item each one stands for, and since when."""
import asyncio
import sqlite3
from datetime import datetime

from devices.base import BaseDevice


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
            if name not in ("items", "assign"):
                raise ValueError("未対応の操作です")
            fields = []
            for key in ("device_id",) if name == "items" else (
                    "experiment_id", "logical_channel", "device_id", "item"):
                value = parameters.get(key)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{key} を入力してください")
                fields.append(value.strip())
            if name == "items":
                return await asyncio.to_thread(history.items, *fields)
            start = parameters.get("valid_from") or None
            if start is not None:
                start = datetime.fromisoformat(start)
                if start.tzinfo is None:
                    raise ValueError("開始日時にはタイムゾーンが必要です")
            await asyncio.to_thread(history.assign, *fields, start)
            return await asyncio.to_thread(history.assignments)
        except sqlite3.Error as error:
            raise ConnectionError("監視履歴の SQLite を読み書きできません") from error


def create_device():
    return ExperimentMapDevice()


create_device.management_plugin = True
