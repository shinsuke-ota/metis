"""NestDAQ run control and monitoring through its Redis server.

The plugin talks to the same Redis keys and pub/sub channel as NestDAQ's own
daq-webctl, so both can be used side by side. Operations that take longer than
the node's request timeout (start and stop of a run wait for every FairMQ
process to change state) are accepted at once and run as a background job whose
progress is published in the ``nestdaq`` monitor. A job that cannot finish is
reported as failed and never retried automatically.
"""
import asyncio
import logging
import os
import re
import shlex
import sqlite3
import time
import uuid
from collections import deque
from contextlib import suppress
from datetime import datetime, timezone

import redis.asyncio as aioredis
from redis.exceptions import RedisError, ResponseError

import operation_log
from devices.base import BaseDevice, DeviceStatus
from devices.programs import allowed_dirs, check_command, parse_command
from . import model, snapshots
from .dataflow import SILENT, DataFlow, describe
from .identity import Identities

LOG = logging.getLogger("metis.nestdaq")
POLL_TIMEOUT = 3.0
WAIT_INTERVAL = 0.2
TOPOLOGY_EVERY = 5  # ticks between topology reads
# How long an auto run change waits for a process that left Redis. After an outage of the network, TCP
# may take up to about two more minutes to resend. Later than this the process counts as gone.
AUTO_RUN_PATIENCE = 300.0
# A start is taken one step at a time: nobody gets the next command before everybody finished this one.
# (state every process rests in before the command, command, state to wait for)
START_STEPS = (("IDLE", "INIT DEVICE", "INITIALIZED"), ("INITIALIZED", "BIND", "BOUND"),
               ("BOUND", "CONNECT", "DEVICE READY"), ("DEVICE READY", "INIT TASK", "READY"))
# Programs run around start and stop. Their command lines live in Redis under the same keys the
# earlier metis_vue/metis_fastapi controller used, so both read the same configuration.
HOOKS = ("pre_start", "post_start", "pre_stop", "post_stop")
HOOK_OUTPUT = 2000  # characters of output kept in the log


def device_list(value, label):
    """Validate a list of METIS device IDs ("node:instance") and drop duplicates."""
    if (not isinstance(value, list) or len(value) > 20
            or not all(isinstance(item, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,100}:[A-Za-z0-9_-]{1,100}", item)
                       for item in value)):
        raise ValueError(f"{label} は \"ノード ID:インスタンス ID\" の一覧です")
    return list(dict.fromkeys(value))


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class JobFailed(Exception):
    """A job that cannot finish; code goes to run_info:daq_error_status like the earlier controller."""

    def __init__(self, message, code="wait_for_state_change"):
        super().__init__(message)
        self.code = code


class NestDAQDevice(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.registry_url = "redis://127.0.0.1:6379/0"
        self.metrics_url = "redis://127.0.0.1:6379/1"
        self.parameters_url = ""  # Redis of parameters:* (parameter-config-uri); empty = registry_url
        self.separator = ":"
        self.step_timeout = 60.0
        self.auto_increment = True
        self.hook_timeout = 60.0
        self.stop_to_idle = True
        self.snapshot_devices = []  # METIS device IDs offering read_scalers, e.g. "Akeno:amaneq"
        self.snapshot_dir = ""
        self.snapshot_stages = list(HOOKS)
        # Boards whose heartbeat frame state follows the run: on after RUN, off before STOP
        # (TCP links first, frames second, as the AMANEQ guide requires). Usually the clock root.
        self.hbf_devices = []
        # Auto run change: once every process has been RUNNING for auto_run_seconds, stop the run
        # and start the next one, like run_info:auto_run_change_* in the earlier controller.
        self.auto_run_enabled = False
        self.auto_run_seconds = 3600
        self.device_request = None
        self.settings_saver = None
        self.recent_snapshots = []
        self.registry = None
        self.metrics_client = None
        self.instances = {}
        self.identities = Identities()
        self.restore_ip_seconds = 5.0  # how often addresses are noted and put back; 0 = never
        self.restore_checked = None  # monotonic time
        self.restore_error = ""
        self.dataflow = DataFlow()
        self.no_data_seconds = 10.0  # how long a RUNNING process may be without data; 0 = never warn
        self.last_seen = {}  # (service, instance) -> monotonic time, for AUTO_RUN_PATIENCE
        self.auto_run_waits_for = []
        self.run_info = {"run_number": None, "latest_run_number": None, "run_comment": "",
                         "daq_error_status": "", "run_start_unix_time": "", "hooks": dict.fromkeys(HOOKS, "")}
        self.metrics = {}
        self.topology = {"endpoints": [], "links": []}
        self.parameters = []
        self.parameter_notifications = None
        self.parameters_error = ""
        self.parameters_client = None
        self.online = False
        self.error = ""
        self.metrics_error = ""
        self.polled_at = None
        self.read_at = None
        self.poll_task = None
        self.ticks = 0
        self.job = None
        self.job_task = None
        self.expected = set()
        self.events = deque(maxlen=50)
        self.device_id = ""

    # ----- settings -----

    def settings(self):
        return {"registry_url": self.registry_url, "metrics_url": self.metrics_url,
                "parameters_url": self.parameters_url,
                "separator": self.separator, "step_timeout": self.step_timeout,
                "auto_increment": self.auto_increment, "hook_timeout": self.hook_timeout,
                "stop_to_idle": self.stop_to_idle, "restore_ip_seconds": self.restore_ip_seconds,
                "no_data_seconds": self.no_data_seconds, "snapshot_devices": self.snapshot_devices,
                "snapshot_dir": self.snapshot_dir, "snapshot_stages": self.snapshot_stages,
                "hbf_devices": self.hbf_devices, "auto_run_enabled": self.auto_run_enabled,
                "auto_run_seconds": self.auto_run_seconds}

    def restore_settings(self, settings):
        self.registry_url = settings.get("registry_url", self.registry_url)
        self.metrics_url = settings.get("metrics_url", self.metrics_url)
        self.parameters_url = settings.get("parameters_url", self.parameters_url)
        self.separator = settings.get("separator", self.separator)
        self.step_timeout = float(settings.get("step_timeout", self.step_timeout))
        self.auto_increment = bool(settings.get("auto_increment", self.auto_increment))
        self.hook_timeout = float(settings.get("hook_timeout", self.hook_timeout))
        self.stop_to_idle = bool(settings.get("stop_to_idle", self.stop_to_idle))
        self.restore_ip_seconds = float(settings.get("restore_ip_seconds", self.restore_ip_seconds))
        self.no_data_seconds = float(settings.get("no_data_seconds", self.no_data_seconds))
        self.snapshot_devices = list(settings.get("snapshot_devices", self.snapshot_devices))
        self.snapshot_dir = settings.get("snapshot_dir", self.snapshot_dir)
        self.snapshot_stages = list(settings.get("snapshot_stages", self.snapshot_stages))
        self.hbf_devices = list(settings.get("hbf_devices", self.hbf_devices))
        self.auto_run_enabled = bool(settings.get("auto_run_enabled", self.auto_run_enabled))
        self.auto_run_seconds = int(settings.get("auto_run_seconds", self.auto_run_seconds))
        try:
            self.recent_snapshots = snapshots.query(10, with_content=False)
        except (sqlite3.Error, OSError, ValueError):
            self.recent_snapshots = []

    def bind_device_request(self, request):
        self.device_request = request

    def bind_settings_saver(self, saver):
        self.settings_saver = saver

    def observe(self, catalog, own_id):
        self.device_id = own_id

    # ----- Redis connections -----

    def client(self):
        if self.registry is None and self.registry_url:
            self.registry = aioredis.Redis.from_url(
                model.normalise_url(self.registry_url), decode_responses=True,
                socket_timeout=POLL_TIMEOUT, socket_connect_timeout=POLL_TIMEOUT)
        if self.registry is None:
            raise ConnectionError("Redis の接続先が未設定です")
        return self.registry

    def metrics_redis(self):
        if self.metrics_client is None and self.metrics_url:
            self.metrics_client = aioredis.Redis.from_url(
                model.normalise_url(self.metrics_url), decode_responses=True,
                socket_timeout=POLL_TIMEOUT, socket_connect_timeout=POLL_TIMEOUT)
        return self.metrics_client

    def parameters_redis(self):
        if not self.parameters_url:
            return self.client()
        if self.parameters_client is None:
            self.parameters_client = aioredis.Redis.from_url(
                model.normalise_url(self.parameters_url), decode_responses=True,
                socket_timeout=POLL_TIMEOUT, socket_connect_timeout=POLL_TIMEOUT)
        return self.parameters_client

    async def read_parameters(self):
        try:
            client = self.parameters_redis()
            self.parameters = await asyncio.wait_for(model.read_parameters(client, self.separator), POLL_TIMEOUT)
            self.parameter_notifications = await asyncio.wait_for(model.keyspace_notifications(client), POLL_TIMEOUT)
            self.parameters_error = ""
        except (RedisError, OSError, ConnectionError, asyncio.TimeoutError) as exc:
            self.parameters, self.parameter_notifications = [], None
            self.parameters_error = f"パラメータを読めません: {exc or type(exc).__name__}"

    async def drop_clients(self):
        for client in (self.registry, self.metrics_client, self.parameters_client):
            if client is not None:
                await client.aclose()
        self.registry = self.metrics_client = self.parameters_client = None

    async def close(self):
        for task in (self.poll_task, self.job_task):
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        await self.drop_clients()

    # ----- polling -----

    def tick(self):
        if self.poll_task is None or self.poll_task.done():
            self.poll_task = asyncio.create_task(self.poll())

    async def poll(self):
        self.ticks += 1
        read_at = time.time()
        try:
            client = self.client()
            self.instances = await asyncio.wait_for(model.read_instances(client, self.separator), POLL_TIMEOUT)
            # Half a second early rather than a whole poll late.
            if self.restore_checked is None or \
                    time.monotonic() - self.restore_checked > self.restore_ip_seconds - 0.5:
                await self.restore_addresses()
            self.run_info = await asyncio.wait_for(model.read_run_info(client), POLL_TIMEOUT)
            if self.ticks % TOPOLOGY_EVERY == 1 or not self.online:
                self.topology = await asyncio.wait_for(model.read_topology(client, self.separator), POLL_TIMEOUT)
                await self.read_parameters()
            self.online, self.error, self.read_at = True, "", read_at
            await self.check_auto_run()
        except (RedisError, OSError, ConnectionError, asyncio.TimeoutError) as exc:
            self.online, self.error = False, f"Redis に接続できません: {exc or type(exc).__name__}"
            self.instances = {}
            self.dataflow = DataFlow()
            return
        finally:
            self.polled_at = utc_now()
        metrics = self.metrics_redis()
        if metrics is None:
            self.metrics, self.metrics_error = {}, ""
            return
        try:
            self.metrics = await asyncio.wait_for(model.read_metrics(metrics, self.separator), POLL_TIMEOUT)
            self.metrics_error = ""
        except (RedisError, OSError, asyncio.TimeoutError) as exc:
            self.metrics, self.metrics_error = {}, f"メトリクスを読めません: {exc or type(exc).__name__}"
        await self.check_dataflow()

    async def check_dataflow(self):
        """Tell when RUNNING processes have no data, and when it comes back."""
        now = time.monotonic()
        # Frames are switched on after RUNNING and off before STOP, so a job may rightly be without data.
        watched = {} if self.job_running() or not self.no_data_seconds else self.instances
        resumed = self.dataflow.update(watched, self.metrics, now, time.time())
        run = self.run_info["latest_run_number"]
        new = {name: entry for name, entry in self.no_data().items() if not entry["told"]}
        for entry in new.values():
            entry["told"] = True
        if new:
            await self.note("no_data", f"ラン {run}: RUNNING なのにデータが流れていません: " + "、".join(
                f"{instance}（{describe(entry['kind'], service, entry['empty'])}）"
                for (service, instance), entry in new.items()), outcome="failed")
        # Those that merely stopped running, or are no longer watched, did not get their data back.
        resumed = {name: entry for name, entry in resumed.items() if watched.get(name, {}).get("state") == "RUNNING"
                   and self.metrics.get(name[1])}
        if resumed:
            await self.note("no_data", f"ラン {run}: データが戻りました: " + "、".join(
                f"{instance}（約 {now - entry['since']:.0f} 秒間なし）" for (_, instance), entry in resumed.items()))

    def no_data(self):
        return self.dataflow.lasting(self.no_data_seconds, time.monotonic()) if self.no_data_seconds else {}

    async def restore_addresses(self):
        """Put back addresses that expired while a process could not reach Redis (see identity.py)."""
        if not self.restore_ip_seconds:
            return
        self.restore_checked = time.monotonic()
        try:
            restored = await asyncio.wait_for(
                self.identities.refresh(self.client(), self.instances, self.separator), POLL_TIMEOUT)
            self.restore_error = ""
        except ResponseError as exc:  # for example EVAL not allowed: monitoring goes on without it
            if str(exc) != self.restore_error:
                self.restore_error = str(exc)
                await self.note("restore_ip", f"IP アドレスの確認・書き戻しができません: {exc}", outcome="failed")
            return
        for (service, instance), ip in restored.items():
            if (service, instance) in self.instances:
                self.instances[(service, instance)]["ip"] = ip
            await self.note("restore_ip", f"Redis から消えていた {service}{self.separator}{instance} の"
                            f" IP アドレス {ip} を書き戻しました", parameters={"instance": instance, "ip": ip})

    def restoring_ip(self):
        """Those of without_ip that the next check is expected to put right."""
        if not self.restore_ip_seconds or self.restore_error:
            return []
        return model.without_ip({name: item for name, item in self.instances.items()
                                 if self.identities.restorable(name)}, self.separator)

    def absent(self):
        """Processes that were in Redis within AUTO_RUN_PATIENCE and are not there now."""
        now = time.monotonic()
        self.last_seen.update(dict.fromkeys(self.instances, now))
        self.last_seen = {name: seen for name, seen in self.last_seen.items() if now - seen < AUTO_RUN_PATIENCE}
        return sorted(self.separator.join(name) for name in self.last_seen.keys() - self.instances.keys())

    def auto_run_due(self):
        """Seconds the current run has been going when an auto run change is due, else None."""
        if not (self.auto_run_enabled and self.online and self.instances) or self.job_running():
            return None
        if any(item["state"] != "RUNNING" for item in self.instances.values()):
            return None
        try:
            started = int(self.run_info["run_start_unix_time"] or 0)
        except ValueError:
            return None
        elapsed = time.time() - started
        return elapsed if started > 0 and elapsed >= self.auto_run_seconds else None

    async def check_auto_run(self):
        absent, elapsed = self.absent(), self.auto_run_due()
        waits_for = absent if elapsed is not None else []
        if waits_for and not self.auto_run_waits_for:
            # Switching now would stop and start the others without the ones that are cut off.
            await self.note("auto_run", "Redis に見えなくなったプロセスが戻るまで、ランの切り替えを待ちます（最長 "
                            f"{AUTO_RUN_PATIENCE:g} 秒）: " + ", ".join(waits_for[:10]))
        self.auto_run_waits_for = waits_for
        # An operation may have started a job during the notes above.
        if elapsed is not None and not absent and self.auto_run_due() is not None:
            self.start_job("auto_run_change", self.run_change(elapsed), dict(self.instances))

    async def run_change(self, elapsed):
        """Stop the run and start the next one. A failure turns auto run off: it is never retried."""
        try:
            # Do not stop a run that is taking data when the next one is known not to start.
            await self.refuse_without_ip(("all",), "ランは止めずに続けています")
            await self.note("auto_run", f"{elapsed:.0f} 秒経過したためランを切り替えます")
            stopped = await self.run_stop(("all",), True)
            started = await self.run_start(None, ("all",))
            return f"{stopped} → {started}"
        except BaseException:
            self.auto_run_enabled = False
            self.save_settings()
            raise

    def save_settings(self):
        """Persist settings changed by the plugin itself (operations are saved by the node)."""
        if self.settings_saver is not None:
            with suppress(sqlite3.Error, OSError):
                self.settings_saver()

    # ----- log of what the plugin itself did -----

    async def note(self, action, detail="", outcome="ok", parameters=None):
        entry = {"at": utc_now(), "action": action, "detail": detail, "outcome": outcome}
        self.events.appendleft(entry)
        (LOG.warning if outcome != "ok" else LOG.info)("%s %s %s", action, outcome, detail)
        await asyncio.to_thread(operation_log.record, "action", self.device_id or "nestdaq", action,
                                parameters, outcome=outcome, detail=detail)

    async def publish(self, command, services=("all",), instances=("all",)):
        message = model.change_state_message(command, services, instances)
        receivers = await self.client().publish("daqctl", message)
        await self.note("publish", f"daqctl {message} (受信 {receivers})",
                        parameters={"command": command, "services": list(services),
                                    "instances": list(instances)})
        return receivers

    # ----- operations -----

    async def operate(self, name, parameters):
        handler = getattr(self, f"op_{name}", None)
        if handler is None or name not in self.manifest["operations"]:
            raise ValueError(f"未対応の操作です: {name}")
        if not isinstance(parameters, dict):
            raise ValueError("parameters はオブジェクトで指定してください")
        try:
            return await handler(parameters)
        except RedisError as exc:
            raise ConnectionError(f"Redis 操作に失敗しました: {exc}") from exc

    async def op_configure(self, parameters):
        registry_url = parameters.get("registry_url", self.registry_url)
        metrics_url = parameters.get("metrics_url", self.metrics_url)
        parameters_url = parameters.get("parameters_url", self.parameters_url)
        if parameters_url == operation_log.mask_text(self.parameters_url):
            parameters_url = self.parameters_url
        # The screen only sees URLs with the password masked; sending one back unchanged keeps the password.
        if registry_url == operation_log.mask_text(self.registry_url):
            registry_url = self.registry_url
        if metrics_url == operation_log.mask_text(self.metrics_url):
            metrics_url = self.metrics_url
        separator = parameters.get("separator", self.separator)
        step_timeout = parameters.get("step_timeout", self.step_timeout)
        auto_increment = parameters.get("auto_increment", self.auto_increment)
        for value, label in ((registry_url, "registry_url"), (metrics_url, "metrics_url"),
                             (parameters_url, "parameters_url")):
            if not isinstance(value, str) or len(value) > 300:
                raise ValueError(f"{label} は文字列で指定してください")
            if value.strip() and not model.normalise_url(value).startswith(("redis://", "rediss://", "unix://")):
                raise ValueError(f"{label} は redis://host:port/db の形式で指定してください")
        if not registry_url.strip():
            raise ValueError("registry_url は必須です")
        if not isinstance(separator, str) or not 1 <= len(separator) <= 3:
            raise ValueError("separator は 1〜3 文字です")
        if type(step_timeout) not in (int, float) or not 1 <= step_timeout <= 3600:
            raise ValueError("step_timeout は 1〜3600 秒です")
        if not isinstance(auto_increment, bool):
            raise ValueError("auto_increment は true/false です")
        hook_timeout = parameters.get("hook_timeout", self.hook_timeout)
        if type(hook_timeout) not in (int, float) or not 1 <= hook_timeout <= 3600:
            raise ValueError("hook_timeout は 1〜3600 秒です")
        stop_to_idle = parameters.get("stop_to_idle", self.stop_to_idle)
        if not isinstance(stop_to_idle, bool):
            raise ValueError("stop_to_idle は true/false です")
        restore_ip_seconds = parameters.get("restore_ip_seconds", self.restore_ip_seconds)
        if type(restore_ip_seconds) not in (int, float) or not (
                restore_ip_seconds == 0 or 1 <= restore_ip_seconds <= 300):
            raise ValueError("restore_ip_seconds は 1〜300 秒、または 0（書き戻さない）です")
        no_data_seconds = parameters.get("no_data_seconds", self.no_data_seconds)
        if type(no_data_seconds) not in (int, float) or not (no_data_seconds == 0 or 3 <= no_data_seconds <= 3600):
            raise ValueError("no_data_seconds は 3〜3600 秒、または 0（知らせない）です")
        snapshot_devices = device_list(parameters.get("snapshot_devices", self.snapshot_devices), "snapshot_devices")
        hbf_devices = device_list(parameters.get("hbf_devices", self.hbf_devices), "hbf_devices")
        snapshot_dir = parameters.get("snapshot_dir", self.snapshot_dir)
        if not isinstance(snapshot_dir, str) or "\0" in snapshot_dir:
            raise ValueError("snapshot_dir は文字列です")
        snapshot_dir = snapshot_dir.strip()
        if snapshot_dir and not (os.path.isabs(snapshot_dir) and os.path.isdir(snapshot_dir)):
            raise ValueError(f"記録ファイルの保存先 {snapshot_dir} は、このノードのホストにある絶対パスのディレクトリで指定してください")
        snapshot_stages = parameters.get("snapshot_stages", self.snapshot_stages)
        if not isinstance(snapshot_stages, list) or not set(snapshot_stages) <= set(HOOKS):
            raise ValueError("snapshot_stages は " + ", ".join(HOOKS) + " の一覧です")
        auto_run_enabled = parameters.get("auto_run_enabled", self.auto_run_enabled)
        if not isinstance(auto_run_enabled, bool):
            raise ValueError("auto_run_enabled は true/false です")
        auto_run_seconds = parameters.get("auto_run_seconds", self.auto_run_seconds)
        if type(auto_run_seconds) is not int or not 60 <= auto_run_seconds <= 7 * 86400:
            raise ValueError("auto_run_seconds は 60〜604800 秒の整数です")
        if self.job_running():
            raise ValueError("実行中のジョブがあるため設定を変更できません")
        if set(parameters) <= {"auto_run_enabled", "auto_run_seconds"}:
            # Turning auto run on or off keeps the Redis connections and the monitored state.
            self.auto_run_enabled, self.auto_run_seconds = auto_run_enabled, auto_run_seconds
            await self.note("auto_run", f"{'有効' if auto_run_enabled else '無効'}、{auto_run_seconds} 秒ごと",
                            parameters={"enabled": auto_run_enabled, "seconds": auto_run_seconds})
            return self.settings()
        await self.drop_clients()
        if (registry_url.strip(), separator) != (self.registry_url, self.separator):
            self.identities, self.last_seen = Identities(), {}  # another NestDAQ
        self.registry_url, self.metrics_url = registry_url.strip(), metrics_url.strip()
        self.parameters_url = parameters_url.strip()
        self.separator, self.step_timeout, self.auto_increment = separator, float(step_timeout), auto_increment
        self.hook_timeout, self.stop_to_idle = float(hook_timeout), stop_to_idle
        self.restore_ip_seconds, self.restore_checked = float(restore_ip_seconds), None
        self.no_data_seconds, self.dataflow = float(no_data_seconds), DataFlow()
        self.snapshot_devices, self.hbf_devices = snapshot_devices, hbf_devices
        self.auto_run_enabled, self.auto_run_seconds = auto_run_enabled, auto_run_seconds
        self.snapshot_dir, self.snapshot_stages = snapshot_dir, [stage for stage in HOOKS if stage in snapshot_stages]
        self.online, self.instances, self.metrics = False, {}, {}
        self.ticks = 0
        return self.settings()

    async def op_set_run_number(self, parameters):
        number = parameters.get("run_number")
        if type(number) is not int or not 0 <= number < 2**63:
            raise ValueError("run_number は 0 以上の整数です")
        await self.client().set("run_info:run_number", number)
        await self.note("set", f"run_info:run_number = {number}")
        self.run_info["run_number"] = number
        return {"run_number": number}

    async def op_increment_run_number(self, parameters):
        number = await self.client().incr("run_info:run_number")
        await self.note("incr", f"run_info:run_number = {number}")
        self.run_info["run_number"] = number
        return {"run_number": number}

    async def op_set_run_comment(self, parameters):
        comment = parameters.get("comment")
        if not isinstance(comment, str) or len(comment) > 1000:
            raise ValueError("comment は 1000 文字以内の文字列です")
        await self.client().set("run_info:run_comment", comment)
        await self.note("set", f"run_info:run_comment = {comment}")
        self.run_info["run_comment"] = comment
        return {"comment": comment}

    async def op_set_hook(self, parameters):
        name, command = parameters.get("name"), parameters.get("command", "")
        if name not in HOOKS:
            raise ValueError("name は " + ", ".join(HOOKS) + " のいずれかです")
        if not isinstance(command, str) or len(command) > 2000:
            raise ValueError("command は文字列です")
        command = command.strip()
        if command:
            check_command(parse_command(command, name), name)
        key = model.HOOK_KEYS[name]
        await self.client().set(key, command)
        await self.note("set", f"{key} = {command}")
        self.run_info["hooks"][name] = command
        return {"name": name, "command": command}

    async def op_run_hook(self, parameters):
        name = parameters.get("name")
        if name not in HOOKS:
            raise ValueError("name は " + ", ".join(HOOKS) + " のいずれかです")
        self.refuse_if_busy()
        if not self.run_info["hooks"].get(name):
            raise ValueError(f"{name} のスクリプトが設定されていません")

        async def single():
            error = await self.run_hook(name, self.run_info["run_number"], ["all"])
            if error:
                raise JobFailed(error, code=f"script_error:{model.HOOK_KEYS[name]}")
            return f"{name} を実行しました"
        return self.start_job("run_hook", single(), {})

    async def op_change_state(self, parameters):
        command = parameters.get("command")
        if command not in model.COMMANDS:
            raise ValueError("command は " + ", ".join(model.COMMANDS) + " のいずれかです")
        services, instances = self.targets(parameters)
        self.refuse_if_busy()
        receivers = await self.publish(command, services, instances)
        return {"command": command, "receivers": receivers}

    async def op_start_run(self, parameters):
        number = parameters.get("run_number")
        if number is not None and (type(number) is not int or not 0 <= number < 2**63):
            raise ValueError("run_number は 0 以上の整数です")
        services, _ = self.targets(parameters, allow_instances=False)
        self.refuse_if_busy()
        current = model.selected(self.instances, services)
        if not current:
            raise ValueError("対象の NestDAQ プロセスが見つかりません")
        if any(item["state"] == "RUNNING" for item in current.values()):
            raise ValueError("RUNNING のプロセスがあります。先にランを停止してください")
        return self.start_job("start_run", self.run_start(number, services), current)

    async def op_stop_run(self, parameters):
        services, _ = self.targets(parameters, allow_instances=False)
        increment = parameters.get("increment", self.auto_increment)
        if not isinstance(increment, bool):
            raise ValueError("increment は true/false です")
        self.refuse_if_busy()
        current = model.selected(self.instances, services)
        if not any(item["state"] == "RUNNING" for item in current.values()):
            raise ValueError("RUNNING のプロセスがありません")
        return self.start_job("stop_run", self.run_stop(services, increment), current)

    async def op_reset_to_idle(self, parameters):
        """Bring every process that can still move back to IDLE, leaving stuck ones to be restarted."""
        self.refuse_if_busy()
        if not self.instances:
            raise ValueError("NestDAQ プロセスが見つかりません")
        return self.start_job("reset_to_idle", self.reset_to_idle(), dict(self.instances))

    async def reset_to_idle(self):
        """RUNNING → STOP, READY → RESET TASK, DEVICE READY/BOUND/INITIALIZED → RESET DEVICE, one instance at a time.

        A process inside a transition (for example INITIALIZING TASK in a device's InitTask loop)
        cannot take a command; it is left alone and named so that it can be restarted.
        """
        self.expected = set()  # processes may legitimately disappear while being reset by hand
        steps = ((("RUNNING",), "STOP", ("READY",)), (("READY",), "RESET TASK", ("DEVICE READY",)),
                 (("DEVICE READY", "BOUND", "INITIALIZED"), "RESET DEVICE", ("IDLE",)))
        for states, command, after in steps:
            self.instances = await model.read_instances(self.client(), self.separator)
            targets = sorted(key for key, item in self.instances.items() if item["state"] in states)
            if not targets:
                continue
            self.job["step"] = f"{command}（{len(targets)} 個）"
            for service, instance in targets:
                await self.publish(command, [service], [f"{service}{self.separator}{instance}"])
            deadline = asyncio.get_running_loop().time() + self.step_timeout
            while True:
                self.instances = await model.read_instances(self.client(), self.separator)
                behind = {f"{service}{self.separator}{instance}": self.instances[(service, instance)]["state"]
                          for service, instance in targets if (service, instance) in self.instances
                          and self.instances[(service, instance)]["state"] not in after
                          and self.instances[(service, instance)]["state"] != "IDLE"}
                if not behind or asyncio.get_running_loop().time() > deadline:
                    break
                await asyncio.sleep(WAIT_INTERVAL)
        self.instances = await model.read_instances(self.client(), self.separator)
        left = {f"{service}{self.separator}{instance}": item["state"]
                for (service, instance), item in self.instances.items() if item["state"] != "IDLE"}
        if left:
            raise JobFailed("IDLE に戻せなかったプロセスがあります（遷移の途中で止まっているものは、プロセスの再起動が必要です）: "
                            + self.describe(left))
        return "すべてのプロセスを IDLE に戻しました"

    async def op_cancel_job(self, parameters):
        if not self.job_running():
            raise ValueError("実行中のジョブはありません")
        self.job_task.cancel()
        return {"job_id": self.job["id"], "status": "cancelling"}

    async def op_set_endpoint(self, parameters):
        key = model.endpoint_key(parameters.get("service"), parameters.get("channel"), self.separator)
        options = model.endpoint_options(parameters.get("options"))
        client = self.client()
        async with client.pipeline(transaction=True) as pipe:
            pipe.delete(key)
            pipe.hset(key, mapping=options)
            await pipe.execute()
        await self.note("topology", f"HSET {key} {options}")
        self.topology = await model.read_topology(client, self.separator)
        return {"key": key, "options": options}

    async def op_delete_endpoint(self, parameters):
        key = model.endpoint_key(parameters.get("service"), parameters.get("channel"), self.separator)
        removed = await self.client().delete(key)
        if not removed:
            raise ValueError("そのエンドポイントはありません")
        await self.note("topology", f"DEL {key}")
        self.topology = await model.read_topology(self.client(), self.separator)
        return {"key": key, "deleted": True}

    async def op_add_link(self, parameters):
        key = model.link_key(parameters, self.separator)
        await self.client().set(key, "none")
        await self.note("topology", f"SET {key} none")
        self.topology = await model.read_topology(self.client(), self.separator)
        return {"key": key}

    async def op_delete_link(self, parameters):
        key = model.link_key(parameters, self.separator)
        if not await self.client().delete(key):
            raise ValueError("そのリンクはありません")
        await self.note("topology", f"DEL {key}")
        self.topology = await model.read_topology(self.client(), self.separator)
        return {"key": key, "deleted": True}

    # ----- device parameters -----

    async def op_set_parameter(self, parameters):
        key = model.parameter_key(parameters.get("name"), self.separator)
        field = model.check_field(parameters.get("field"))
        value = parameters.get("value")
        if isinstance(value, bool) or type(value) in (int, float):
            value = str(value).lower() if isinstance(value, bool) else str(value)
        if not isinstance(value, str) or len(value) > 10000 or "\0" in value:
            raise ValueError("値は 10000 文字までの文字列で指定してください")
        client = self.parameters_redis()
        if await client.type(key) not in ("hash", "none"):
            raise ValueError(f"{key} はハッシュではないため、この画面では編集できません")
        previous = await client.hget(key, field)
        await client.hset(key, field, value)
        shown = operation_log.redact({"field": field, "value": value})["value"]
        await self.note("parameter", f"HSET {key} {field} {shown}",
                        parameters={"name": parameters["name"], "field": field})
        await self.read_parameters()
        return {"key": key, "field": field, "created": previous is None,
                "notifications": self.parameter_notifications}

    async def op_delete_parameter(self, parameters):
        key = model.parameter_key(parameters.get("name"), self.separator)
        field = model.check_field(parameters.get("field"))
        if not await self.parameters_redis().hdel(key, field):
            raise ValueError(f"{key} に {field} はありません")
        await self.note("parameter", f"HDEL {key} {field}", parameters={"name": parameters["name"], "field": field})
        await self.read_parameters()
        return {"key": key, "field": field, "deleted": True}

    async def op_enable_keyspace_notifications(self, parameters):
        """CONFIG SET notify-keyspace-events AKE, as daq-webctl does at start-up."""
        client = self.parameters_redis()
        await client.config_set("notify-keyspace-events", "AKE")
        await self.note("parameter", "CONFIG SET notify-keyspace-events AKE")
        await self.read_parameters()
        return {"notifications": self.parameter_notifications}

    def targets(self, parameters, allow_instances=True):
        services = parameters.get("services", ["all"])
        instances = parameters.get("instances", ["all"])
        if not isinstance(services, list) or not services:
            raise ValueError("services は 1 つ以上の名前の配列です")
        for name in services:
            if name != "all":
                model.check_name(name, "サービス名")
        if not allow_instances and instances != ["all"]:
            raise ValueError("この操作ではサービス単位でのみ指定できます")
        if not isinstance(instances, list) or not instances:
            raise ValueError("instances は 1 つ以上の名前の配列です")
        for name in instances:
            if name != "all":
                service, _, instance = name.partition(self.separator)
                model.check_name(service, "サービス名")
                model.check_name(instance, "インスタンス名")
        return services, instances

    # ----- background jobs -----

    def job_running(self):
        return self.job_task is not None and not self.job_task.done()

    def refuse_if_busy(self):
        if self.job_running():
            raise ValueError(f"ジョブ {self.job['operation']} の実行中です")
        if not self.online:
            raise ConnectionError(self.error or "Redis に接続していません")

    def start_job(self, operation, coroutine, targets):
        job_id = uuid.uuid4().hex[:12]
        self.expected = set(targets)
        self.job = {"id": job_id, "operation": operation, "status": "running", "step": "",
                    "message": "", "started_at": utc_now(), "finished_at": None}
        self.job_task = asyncio.create_task(self.run_job(coroutine))
        return {"job_id": job_id, "status": "accepted"}

    async def run_job(self, coroutine):
        job = self.job
        error_status = ""
        try:
            await self.note(job["operation"], "開始", outcome="started", parameters={"job_id": job["id"]})
            await self.client().set("run_info:daq_error_status", "")
            message = await coroutine
            job.update(status="succeeded", message=message or "")
        except asyncio.CancelledError:
            job.update(status="cancelled", message=f"{job['step']} の途中で中止しました")
        except JobFailed as exc:
            job.update(status="failed", message=str(exc))
            error_status = exc.code
        except (RedisError, OSError, asyncio.TimeoutError) as exc:
            job.update(status="failed", message=f"Redis 操作に失敗しました: {exc}")
            error_status = "publish_error"
        except Exception as exc:  # keep the job record truthful whatever happens
            LOG.exception("NestDAQ job failed")
            job.update(status="failed", message=f"{type(exc).__name__}: {exc}")
        finally:
            coroutine.close()  # never started if cancelled during the first note
        job["finished_at"] = utc_now()
        if error_status:
            with suppress(RedisError, OSError, ConnectionError):
                await self.client().set("run_info:daq_error_status", error_status)
        await self.note(job["operation"], job["message"],
                        outcome="ok" if job["status"] == "succeeded" else job["status"],
                        parameters={"job_id": job["id"]})

    async def not_yet(self, services, allowed, label):
        """{process: state} of the addressed instances that are not in one of the allowed states.

        The instances present when the job was accepted must all stay: one whose
        key expires mid-run (the process died) fails the job instead of letting
        the rest of the pipeline carry on without it.
        """
        self.instances = await model.read_instances(self.client(), self.separator)
        current = model.selected(self.instances, services)
        missing = sorted(f"{service}{self.separator}{instance}"
                         for service, instance in self.expected - current.keys())
        if missing:
            raise JobFailed("対象の NestDAQ プロセスがいなくなりました: " + ", ".join(missing[:10]))
        behind = {f"{service}{self.separator}{instance}": item["state"]
                  for (service, instance), item in current.items() if item["state"] not in allowed}
        if "ERROR" in behind.values():
            raise JobFailed(f"{label} に失敗: ERROR 状態のプロセス {self.describe(behind)}")
        return behind

    async def wait_until(self, check, label):
        """Repeat check() until it reports nobody behind; it returns {process: what it still waits for}."""
        self.job["step"] = f"{label} を待機中"
        deadline = asyncio.get_running_loop().time() + self.step_timeout
        while True:
            behind = await check()
            if not behind:
                return
            if asyncio.get_running_loop().time() > deadline:
                hint = ""
                if "INITIALIZING TASK" in behind.values():
                    hint = ("。INITIALIZING TASK のプロセスはデバイスの InitTask の中で止まっています（AmQStrTdcSampler と"
                            " STFBuilder は FEMInfo の送受信が終わるまで待ち続けます）。このプロセスは状態遷移コマンドを"
                            "受け付けないので、再起動してから「IDLE に戻す」を使ってください")
                raise JobFailed(f"{self.step_timeout:g} 秒以内に {label} になりませんでした: {self.describe(behind)}{hint}")
            await asyncio.sleep(WAIT_INTERVAL)

    async def wait_for(self, services, allowed, label):
        """Wait until every addressed instance is in one of the allowed states."""
        await self.wait_until(lambda: self.not_yet(services, allowed, label), label)

    async def refuse_without_ip(self, services, note):
        """Fail when a process to be started, or one it connects to, has lost its address."""
        await self.restore_addresses()
        topology = await model.read_topology(self.client(), self.separator)
        names = model.without_ip(model.selected(self.instances, model.with_peers(services, topology)), self.separator)
        if names:
            raise JobFailed("IP アドレスが Redis から消えているプロセスがあります: " + ", ".join(names[:10])
                            + "。このまま接続すると相手のプロセスが落ちることがあります。"
                            + f"これらのプロセスを再起動してください（{note}）")

    async def line_up(self, services):
        """Before a start: everybody at rest in the same state, with nothing left from the last run."""
        await self.wait_for(services, model.STABLE_STATES, "遷移途中のプロセスがない状態")
        current = model.selected(self.instances, services)
        await self.refuse_without_ip(services, "状態遷移コマンドは送っていません")
        if len({item["state"] for item in current.values()}) > 1:
            # For example a process restarted while the others stayed connected to its old address.
            states = {}
            for (_, instance), item in sorted(current.items()):
                states.setdefault(item["state"], []).append(instance)
            raise JobFailed("プロセスの状態がそろっていません（" + "、".join(
                f"{state}: {', '.join(names[:5])}{f' ほか {len(names) - 5} 個' if len(names) > 5 else ''}"
                for state, names in states.items())
                + "）。「IDLE に戻す」でそろえてから開始してください。状態遷移コマンドは送っていません")
        if not any(item["state"] == "IDLE" for item in current.values()):
            return

        async def leftovers():
            channels = await model.read_channels(self.client(), self.separator)
            return {f"{service}{self.separator}{instance}": "前回の接続情報が残っている"
                    for service, instance in current
                    if any(item["peers"] for item in channels.get((service, instance), {}).values())}
        # A process appends its peers to this list, so an old one would be counted twice. RESET DEVICE deletes
        # it; that of a killed process expires after its --max-ttl. Other keys do not matter: nestdaq rewrites
        # them, and leaves the channel hash of a bind channel without a link behind for ever.
        await self.wait_until(leftovers, "前回の接続情報が消えた状態")

    async def advance(self, services, before, command, after):
        """Send one command to processes that are all in the state before it, and wait for all of them."""
        current = model.selected(await model.read_instances(self.client(), self.separator), services)
        passed = model.STABLE_STATES[model.STABLE_STATES.index(after):]
        if any(item["state"] == before for item in current.values()):
            self.job["step"] = command
            await self.publish(command, services)
            await self.wait_for(services, passed, after)
        # The checks also run for a step done earlier: a start that failed on them may be requested again.
        targets = model.selected(self.instances, services)
        states = {item["state"] for item in targets.values()}
        if after == "INITIALIZED" and states & {"INITIALIZED", "BOUND"}:
            # The last moment to find out: connecting to a wrong set of peers hangs or kills processes.
            await self.refuse_without_ip(services, "そのあと「IDLE に戻す」を使ってください")
            problems = model.peer_problems(self.instances, await model.read_channels(self.client(), self.separator),
                                           await model.read_topology(self.client(), self.separator),
                                           targets, self.separator)
            if problems:
                raise JobFailed("接続相手の数え方がプロセス間で合っていません: " + self.describe(problems)
                                + "。「IDLE に戻す」のあとで開始し直してください")
        elif after == "BOUND" and "BOUND" in states:
            # BOUND is shown before the process has looked up its peers' addresses.
            async def looking_up():
                return (await self.not_yet(services, passed, after)
                        or model.unconnected(await model.read_channels(self.client(), self.separator),
                                             targets, self.separator))
            await self.wait_until(looking_up, "接続先アドレスが確定した状態")

    @staticmethod
    def describe(behind):
        items = [f"{name}={state}" for name, state in sorted(behind.items())]
        return ", ".join(items[:10]) + (f" ほか {len(items) - 10} 件" if len(items) > 10 else "")

    async def take_snapshot(self, stage, run_number, *, manual=False):
        """Read the configured scaler devices and store the result; returns an error text or ''."""
        if not self.snapshot_devices or (not manual and stage not in self.snapshot_stages):
            return ""
        if self.job_running():
            self.job["step"] = f"{stage} のスケーラー記録"
        payload, errors = {}, []
        for device_id in self.snapshot_devices:
            try:
                if self.device_request is None:
                    raise ConnectionError("ノードの操作経路がありません")
                result = await self.device_request(device_id, "read_scalers", {}, 10)
                if not isinstance(result, dict) or not isinstance(result.get("payload"), dict):
                    raise ValueError("read_scalers の応答形式が不正です")
                payload.update(result["payload"])
            except Exception as exc:  # one unreachable board must not lose the others
                errors.append(f"{device_id}: {exc or type(exc).__name__}")
        content = {"header": {"status": -1 if errors else 0,
                              "message": "; ".join(errors) if errors else
                              "success for " + ", ".join(self.snapshot_devices)},
                   "payload": payload}
        try:
            entry, file_error = await asyncio.to_thread(snapshots.save, run_number, stage, content, self.snapshot_dir)
        except sqlite3.Error as exc:
            entry, file_error = None, f"記録を保存できません: {exc}"
        if file_error:
            errors.append(file_error)
        if entry:
            self.recent_snapshots = [entry, *self.recent_snapshots][:10]
        error = "; ".join(errors)
        await self.note("snapshot", f"{stage} run {run_number}: {len(payload)} 系統"
                        + (f" → {entry['file']}" if entry and entry["file"] else "") + (f"（{error}）" if error else ""),
                        outcome="failed" if error else "ok", parameters={"stage": stage})
        return f"{stage} のスケーラー記録: {error}" if error else ""

    async def set_hbf(self, on):
        """Switch heartbeat frames of the configured boards; returns an error text or ''."""
        if not self.hbf_devices:
            return ""
        label = "ON" if on else "OFF"
        if self.job_running():
            self.job["step"] = f"heartbeat frame {label}"
        errors = []
        for device_id in self.hbf_devices:
            try:
                if self.device_request is None:
                    raise ConnectionError("ノードの操作経路がありません")
                await self.device_request(device_id, "set_hbf_state", {"on": on}, 10)
            except Exception as exc:  # report and go on; never retried
                errors.append(f"{device_id}: {exc or type(exc).__name__}")
        error = "; ".join(errors)
        await self.note("hbf", f"{label} " + ", ".join(self.hbf_devices) + (f"（{error}）" if error else ""),
                        outcome="failed" if error else "ok", parameters={"on": on})
        return f"heartbeat frame {label}: {error}" if error else ""

    async def op_take_snapshot(self, parameters):
        stage = parameters.get("stage", "manual")
        if stage not in (*HOOKS, "manual"):
            raise ValueError("stage は " + ", ".join(HOOKS) + "、manual のいずれかです")
        if not self.snapshot_devices:
            raise ValueError("記録するデバイスが設定されていません")
        error = await self.take_snapshot(stage, self.run_info["run_number"], manual=True)
        return {"stage": stage, "error": error, "snapshot": self.recent_snapshots[0] if self.recent_snapshots else None}

    async def op_list_snapshots(self, parameters):
        limit = parameters.get("limit", 20)
        number = parameters.get("run_number")
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("limit は 1〜500 です")
        if number is not None and type(number) is not int:
            raise ValueError("run_number は整数です")
        return {"snapshots": await asyncio.to_thread(snapshots.query, limit, number)}

    async def run_hook(self, name, run_number, services):
        """Run a configured pre/post program; returns an error text or ''. Never retried."""
        line = ((await self.client().get(model.HOOK_KEYS[name])) or "").strip()
        if not line:
            return ""
        self.job["step"] = name
        try:
            command = check_command(parse_command(line, name), name)
        except ValueError as exc:
            await self.note("hook", str(exc), outcome="failed", parameters={"hook": name})
            return str(exc)
        env = {**os.environ, "METIS_HOOK": name, "METIS_RUN_NUMBER": "" if run_number is None else str(run_number),
               "METIS_SERVICES": ",".join(services), "NESTDAQ_REGISTRY_URL": self.registry_url,
               "NESTDAQ_METRICS_URL": self.metrics_url}
        process = await asyncio.create_subprocess_exec(
            *command, env=env, stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, start_new_session=True)
        try:
            output, _ = await asyncio.wait_for(process.communicate(), self.hook_timeout)
            error = "" if process.returncode == 0 else f"{name} が終了コード {process.returncode} で終わりました"
        except asyncio.TimeoutError:
            process.kill()
            output, _ = await process.communicate()
            error = f"{name} が {self.hook_timeout:g} 秒で終わらないため止めました"
        except asyncio.CancelledError:
            process.kill()
            await process.wait()
            raise
        text = output.decode(errors="replace")[-HOOK_OUTPUT:]
        await self.note("hook", f"{shlex.join(command)} → exit {process.returncode}\n{text}".rstrip(),
                        outcome="failed" if error else "ok", parameters={"hook": name})
        return error

    async def run_start(self, number, services):
        client = self.client()
        await self.line_up(services)
        if number is not None:
            await client.set("run_info:run_number", number)
            await self.note("set", f"run_info:run_number = {number}")
        current_number = number if number is not None else await client.get("run_info:run_number")
        warnings = [error for error in [await self.take_snapshot("pre_start", current_number)] if error]
        # As in the earlier controller, a failing pre-start script stops the sequence before CONNECT.
        error = await self.run_hook("pre_start", current_number, services)
        if error:
            raise JobFailed(f"{error}。状態遷移コマンドは送っていません",
                            code=f"script_error:{model.HOOK_KEYS['pre_start']}")
        for before, command, after in START_STEPS:
            await self.advance(services, before, command, after)
        run_number = await client.get("run_info:run_number")
        if run_number is not None:
            await client.set("run_info:latest_run_number", run_number)
            await self.note("set", f"run_info:latest_run_number = {run_number}")
        await client.set("run_info:run_start_unix_time", int(time.time()))
        self.job["step"] = "RUN"
        await self.publish("RUN", services)
        await self.wait_for(services, ("RUNNING",), "RUNNING")
        self.run_info = await model.read_run_info(client)
        # Frames go on only once every process has its links up, so the run starts on a frame boundary.
        error = await self.set_hbf(True)
        if error:
            raise JobFailed(f"ラン {run_number} は RUNNING ですが、{error}", code="hbf_error")
        message = f"ラン {run_number} を開始しました"
        warnings += [error for error in [await self.take_snapshot("post_start", run_number),
                                         await self.run_hook("post_start", run_number, services)] if error]
        return message + "".join(f"（ただし {warning}）" for warning in warnings)

    async def run_stop(self, services, increment):
        client = self.client()
        latest = await client.get("run_info:latest_run_number")
        # A failing pre-stop must not keep the run going: it is reported, and STOP is sent anyway.
        warnings = [error for error in [await self.take_snapshot("pre_stop", latest),
                                        await self.run_hook("pre_stop", latest, services),
                                        await self.set_hbf(False)] if error]
        self.job["step"] = "STOP"
        await self.publish("STOP", services)
        await self.wait_for(services, [state for state in model.STATES if state != "RUNNING"], "停止")
        if self.stop_to_idle:
            # Like the earlier controller: STOP → RESET TASK → RESET DEVICE, ending in IDLE.
            self.job["step"] = "RESET TASK"
            await self.publish("RESET TASK", services)
            await self.wait_for(services, ("DEVICE READY", "BOUND", "INITIALIZED", "IDLE"), "DEVICE READY")
            self.job["step"] = "RESET DEVICE"
            await self.publish("RESET DEVICE", services)
            await self.wait_for(services, ("IDLE",), "IDLE")
        warnings += [error for error in [await self.take_snapshot("post_stop", latest),
                                         await self.run_hook("post_stop", latest, services)] if error]
        message = f"ラン {latest} を停止しました"
        if increment:
            number = await client.incr("run_info:run_number")
            await self.note("incr", f"run_info:run_number = {number}")
            message += f"（次のラン番号 {number}）"
        self.run_info = await model.read_run_info(client)
        return message + "".join(f"（ただし {warning}）" for warning in warnings)

    # ----- monitors -----

    def read_times(self):
        return {} if self.read_at is None else dict.fromkeys(
            ("nestdaq/services", "nestdaq/summary", "nestdaq/run_number"), self.read_at)

    def history_kinds(self):
        return {
            "nestdaq": "change", "nestdaq/polled_at": "off",  # the times of reading are kept anyway
            **{f"nestdaq/services/*/instances/*/{name}": "series" for name in (
                "cpu", "ram", "msg_in", "msg_out", "mb_in", "mb_out")}}

    def monitors(self):
        services = {}
        for (service, instance), item in sorted(self.instances.items()):
            entry = services.setdefault(service, {"service": service, "counts": {}, "instances": []})
            entry["counts"][item["state"]] = entry["counts"].get(item["state"], 0) + 1
            metrics = self.metrics.get(instance, {})
            entry["instances"].append({"instance": instance, **item,
                                       **{key: metrics.get(key) for key in (
                                           "cpu", "ram", "msg_in", "msg_out", "mb_in", "mb_out")}})
        return {"nestdaq": {
            "online": self.online, "error": self.error, "metrics_error": self.metrics_error,
            "registry_url": operation_log.mask_text(self.registry_url),
            "parameters_url": operation_log.mask_text(self.parameters_url),
            "parameters": operation_log.redact_parameters(self.parameters),
            "parameter_notifications": self.parameter_notifications, "parameters_error": self.parameters_error,
            "metrics_url": operation_log.mask_text(self.metrics_url),
            "separator": self.separator, "step_timeout": self.step_timeout,
            "auto_increment": self.auto_increment, "polled_at": self.polled_at,
            "hooks": self.run_info["hooks"], "hook_timeout": self.hook_timeout, "stop_to_idle": self.stop_to_idle,
            "run_comment": self.run_info["run_comment"], "daq_error_status": self.run_info["daq_error_status"],
            "run_start_unix_time": self.run_info["run_start_unix_time"],
            "snapshot_devices": self.snapshot_devices, "snapshot_dir": self.snapshot_dir,
            "snapshot_stages": self.snapshot_stages, "recent_snapshots": self.recent_snapshots,
            "hbf_devices": self.hbf_devices, "auto_run_enabled": self.auto_run_enabled,
            "auto_run_seconds": self.auto_run_seconds,
            "allowed_dirs": [str(path) for path in allowed_dirs()],
            "without_ip": model.without_ip(self.instances, self.separator),
            "restoring_ip": self.restoring_ip(), "restore_ip_seconds": self.restore_ip_seconds,
            "no_data_seconds": self.no_data_seconds,
            "no_data": [{"instance": instance, "kind": entry["kind"], "since": round(entry["at"]),
                         "text": describe(entry["kind"], service, entry["empty"])}
                        for (service, instance), entry in self.no_data().items()],
            "summary": model.summarise(self.instances) if self.online else None,
            "run_number": self.run_info["run_number"], "latest_run_number": self.run_info["latest_run_number"],

            "services": list(services.values()), "topology": self.topology,
            "job": dict(self.job) if self.job else None, "events": list(self.events)[:20],
            "commands": list(model.COMMANDS), "endpoint_fields": list(model.ENDPOINT_FIELDS),
        }}

    def status(self):
        if not self.online:
            return DeviceStatus.UNKNOWN
        no_data = self.no_data()
        if any(item["state"] == "ERROR" for item in self.instances.values()) or any(
                entry["kind"] == SILENT for entry in no_data.values()):
            return DeviceStatus.CRITICAL
        if self.job and self.job["status"] == "failed" or no_data or model.without_ip(self.instances):
            return DeviceStatus.WARNING
        return DeviceStatus.HEALTHY


def create_device():
    return NestDAQDevice()
