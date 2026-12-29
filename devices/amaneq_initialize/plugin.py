"""Initialize Str-HRTDC boards reachable from this plugin's node."""
import asyncio

from devices.base import BaseDevice


class AmaneqInitialize(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.boards = {}
        self.results = {}
        self.dispatch = None

    def bind_device_request(self, request):
        self.request = request

    def observe(self, catalog, own_id):
        boards = {}
        for device_id, info in catalog.items():
            if info["plugin"]["plugin_id"] != "amaneq":
                continue
            data = info["monitors"].get("amaneq", {})
            job = data.get("initialization") or {}
            result = self.results.get(device_id)
            connected = info["connected"]
            if result and result.get("id") == job.get("id") and result.get("id") and connected:
                self.results[device_id] = job
            boards[device_id] = {
                "id": device_id, "connected": connected, "host": data.get("host"),
                "ready": connected and data.get("online") and data.get("firmware") == "Str-HRTDC"
                and job.get("state") not in ("queued", "running"),
            }
        self.boards = boards

    def history_kinds(self):
        return {"initialization": "change"}

    def monitors(self):
        return {"initialization": {
            "boards": list(self.boards.values()),
            "results": {key: dict(result) for key, result in self.results.items()},
        }}

    async def send(self, device_id):
        try:
            self.results[device_id] = await self.request(device_id, "initialize", {})
        except (ValueError, ConnectionError, TimeoutError) as exc:
            self.results[device_id] = {"state": "unconfirmed", "error": str(exc)}

    async def initialize(self, targets):
        await asyncio.gather(*(self.send(device_id) for device_id in targets))

    async def close(self):
        if self.dispatch is not None:
            await self.dispatch

    async def operate(self, name, parameters):
        if name != "initialize" or set(parameters) != {"devices"}:
            raise ValueError("未対応の操作です")
        targets = parameters["devices"]
        if (not isinstance(targets, list) or not targets
            or any(not isinstance(target, str) or not self.boards.get(target, {}).get("ready")
                   or self.results.get(target, {}).get("state") in ("sending", "queued", "running")
                   for target in targets)
            or len(set(targets)) != len(targets)):
            raise ValueError("初期化可能な Str-HRTDC を選択してください")
        if self.dispatch is not None and not self.dispatch.done():
            raise ValueError("初期化要求を送信中です")
        for target in targets:
            self.results[target] = {"state": "sending"}
        self.dispatch = asyncio.create_task(self.initialize(targets))
        return {"accepted": targets}


def create_device():
    return AmaneqInitialize()


create_device.management_plugin = True
create_device.publish_by_default = False
