"""Start and stop long-running programs on this node's host.

Intended for the FairMQ processes of NestDAQ (``start_device.sh Sampler`` and the
like) but usable for any program that runs until it is told to stop. Each
program is started in its own session with its output appended to a log file
next to the node database, so it keeps running, and is found again, when the
node itself restarts.

Programs can only be taken from the directories the host administrator lists in
the ``METIS_PROCESS_ALLOWED_DIRS`` environment variable (separated by ``:``).
Without it the plugin can show nothing but refuses every configuration: the
settings screen is open to everyone who can reach the node, so the set of
programs it may run is decided on the host itself.
"""
import asyncio
import os
import re
import signal
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import operation_log
from devices.base import BaseDevice, DeviceStatus

NAME = re.compile(r"[A-Za-z0-9_.\-]{1,64}")
STOP_TIMEOUT = 10.0
MAX_LOG_BYTES = 20 * 1024 * 1024
MAX_PROCESSES = 64


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def allowed_dirs():
    value = os.getenv("METIS_PROCESS_ALLOWED_DIRS", "")
    return [Path(item).resolve() for item in value.split(os.pathsep) if item.strip()]


def log_dir():
    return Path(os.getenv("NODE_DB", "node.sqlite3")).resolve().parent / "process-logs"


def start_ticks(pid):
    """Kernel start time of a process: tells a PID apart from a later reuse, and survives exec."""
    try:
        return int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19])
    except (OSError, ValueError, IndexError):
        return None


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    # A zombie still answers kill(0); it is gone for our purposes.
    try:
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] != "Z"
    except OSError:
        return True


def validate(definition):
    if not isinstance(definition, dict):
        raise ValueError("各プロセスはオブジェクトで指定してください")
    name = definition.get("name")
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError("name は英数字・_・-・. の 1〜64 文字です")
    command = definition.get("command")
    if (not isinstance(command, list) or not command or len(command) > 100
            or not all(isinstance(part, str) and part and "\0" not in part and len(part) < 1000 for part in command)):
        raise ValueError(f"{name}: command は空でない文字列の配列です（例 [\"/opt/nestdaq/bin/start_device.sh\", \"Sampler\"]）")
    roots = allowed_dirs()
    if not roots:
        raise ValueError("このホストでは METIS_PROCESS_ALLOWED_DIRS が設定されていないため、プロセスを登録できません")
    executable = Path(command[0])
    if not executable.is_absolute():
        raise ValueError(f"{name}: 実行ファイルは絶対パスで指定してください")
    resolved = executable.resolve()
    if not any(resolved.is_relative_to(root) for root in roots):
        raise ValueError(f"{name}: {resolved} は許可されたディレクトリ（{', '.join(map(str, roots))}）の外です")
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise ValueError(f"{name}: {resolved} は実行できるファイルではありません")
    cwd = definition.get("cwd", "")
    if not isinstance(cwd, str) or (cwd and not Path(cwd).is_absolute()):
        raise ValueError(f"{name}: cwd は絶対パスか空欄です")
    if cwd and not Path(cwd).is_dir():
        raise ValueError(f"{name}: 作業ディレクトリ {cwd} がありません")
    env = definition.get("env", {})
    if not isinstance(env, dict) or not all(
            isinstance(k, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) and isinstance(v, str)
            for k, v in env.items()):
        raise ValueError(f"{name}: env は 名前→文字列 のオブジェクトです")
    label = definition.get("label", "")
    if not isinstance(label, str) or len(label) > 100:
        raise ValueError(f"{name}: label は 100 文字以内です")
    return {"name": name, "command": list(command), "cwd": cwd, "env": dict(env), "label": label.strip()}


class ProcessDevice(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.definitions = {}
        self.running = {}  # name -> {"pid", "started_at", "cmdline", "popen" (absent when adopted)}
        self.finished = {}  # name -> {"exit_code", "exited_at", "unexpected"}
        self.desired = {}  # name -> True when an operator started it and has not stopped it
        self.stopping = {}  # name -> task
        self.device_id = ""

    # ----- settings -----

    def settings(self):
        return {"processes": list(self.definitions.values()),
                "running": {name: {key: info[key] for key in ("pid", "started_at", "start_ticks")}
                            for name, info in self.running.items()},
                "desired": self.desired}

    def restore_settings(self, settings):
        self.definitions = {item["name"]: item for item in settings.get("processes", [])}
        self.desired = dict(settings.get("desired", {}))
        for name, info in settings.get("running", {}).items():
            # Adopt a program left running across a node restart, if it is still the same one.
            current = start_ticks(info.get("pid", 0))
            if current is not None and current == info.get("start_ticks") and alive(info["pid"]):
                self.running[name] = dict(info)
            elif self.desired.get(name):
                self.finished[name] = {"exit_code": None, "exited_at": None, "unexpected": True}

    def observe(self, catalog, own_id):
        self.device_id = own_id

    async def note(self, action, name, detail="", outcome="ok"):
        await asyncio.to_thread(operation_log.record, "action", self.device_id or "process", action,
                                {"name": name}, outcome=outcome, detail=detail)

    # ----- supervision -----

    def tick(self):
        for name, info in list(self.running.items()):
            popen = info.get("popen")
            if popen is not None:
                code = popen.poll()
                if code is None:
                    continue
            else:
                if alive(info["pid"]):
                    continue
                code = None
            del self.running[name]
            unexpected = bool(self.desired.get(name)) and name not in self.stopping
            self.finished[name] = {"exit_code": code, "exited_at": utc_now(), "unexpected": unexpected}
            if unexpected:
                asyncio.create_task(self.note("exited", name, f"予期せず終了 (exit {code})", outcome="failed"))

    async def close(self):
        # Programs are left running on purpose: a node restart must not stop the DAQ.
        for task in self.stopping.values():
            task.cancel()

    # ----- operations -----

    async def operate(self, name, parameters):
        if not isinstance(parameters, dict):
            raise ValueError("parameters はオブジェクトで指定してください")
        if name == "configure":
            return self.configure(parameters)
        if name in ("start_all", "stop_all"):
            names = [n for n in self.definitions if (n not in self.running) == (name == "start_all")]
            results = {}
            for target in names:
                try:
                    results[target] = await (self.start(target) if name == "start_all" else self.stop(target))
                except (ValueError, OSError) as exc:
                    results[target] = {"error": str(exc)}
            return results
        target = parameters.get("name")
        if target not in self.definitions:
            raise ValueError("登録されていないプロセスです")
        if name == "start":
            return await self.start(target)
        if name == "stop":
            return await self.stop(target)
        if name == "tail":
            lines = parameters.get("lines", 50)
            if type(lines) is not int or not 1 <= lines <= 1000:
                raise ValueError("lines は 1〜1000 です")
            return {"name": target, "text": await asyncio.to_thread(self.tail, target, lines)}
        raise ValueError(f"未対応の操作です: {name}")

    def configure(self, parameters):
        items = parameters.get("processes")
        if not isinstance(items, list) or len(items) > MAX_PROCESSES:
            raise ValueError(f"processes は {MAX_PROCESSES} 個以内の配列です")
        definitions = {}
        for item in items:
            definition = validate(item)
            if definition["name"] in definitions:
                raise ValueError(f"名前 {definition['name']} が重複しています")
            definitions[definition["name"]] = definition
        removed_running = [name for name in self.running if name not in definitions]
        if removed_running:
            raise ValueError("実行中のプロセスは削除できません: " + ", ".join(removed_running))
        self.definitions = definitions
        self.desired = {name: value for name, value in self.desired.items() if name in definitions}
        self.finished = {name: value for name, value in self.finished.items() if name in definitions}
        return {"processes": list(definitions.values())}

    def log_path(self, name):
        return log_dir() / f"{name}.log"

    async def start(self, name):
        if name in self.running:
            raise ValueError(f"{name} は実行中です（PID {self.running[name]['pid']}）")
        definition = validate(self.definitions[name])  # the allowed directories may have changed
        path = self.log_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
            path.replace(path.with_suffix(".log.1"))
        with open(path, "ab") as log:
            log.write(f"\n===== {utc_now()} start {definition['command']} =====\n".encode())
            log.flush()
            popen = subprocess.Popen(definition["command"], cwd=definition["cwd"] or None,
                                     env={**os.environ, **definition["env"]}, stdin=subprocess.DEVNULL,
                                     stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        self.running[name] = {"pid": popen.pid, "started_at": utc_now(), "popen": popen,
                              "start_ticks": start_ticks(popen.pid)}
        self.finished.pop(name, None)
        self.desired[name] = True
        await self.note("start", name, f"PID {popen.pid}: {' '.join(definition['command'])}")
        return {"name": name, "pid": popen.pid}

    async def stop(self, name):
        info = self.running.get(name)
        self.desired[name] = False
        if info is None:
            raise ValueError(f"{name} は実行されていません")
        if name in self.stopping:
            return {"name": name, "status": "stopping"}
        self.stopping[name] = asyncio.create_task(self.terminate(name, info))
        return {"name": name, "status": "stopping"}

    async def terminate(self, name, info):
        pid = info["pid"]
        try:
            try:
                os.killpg(pid, signal.SIGTERM)
            except ProcessLookupError:
                return
            except PermissionError:
                os.kill(pid, signal.SIGTERM)
            await self.note("stop", name, f"SIGTERM → PID {pid}")
            deadline = asyncio.get_running_loop().time() + STOP_TIMEOUT
            while asyncio.get_running_loop().time() < deadline:
                if not self.group_alive(info):
                    return
                await asyncio.sleep(0.2)
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                return
            await self.note("stop", name, f"{STOP_TIMEOUT:g} 秒で終了しないため SIGKILL → PID {pid}",
                            outcome="forced")
        finally:
            self.tick()
            self.stopping.pop(name, None)

    @staticmethod
    def group_alive(info):
        """True while any process of the program's group remains, not just its leader."""
        popen = info.get("popen")
        if popen is not None:
            popen.poll()  # reap the leader so its zombie does not keep the group alive
        try:
            os.killpg(info["pid"], 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    def tail(self, name, lines):
        path = self.log_path(name)
        if not path.exists():
            return ""
        with open(path, "rb") as log:
            log.seek(0, os.SEEK_END)
            size = log.tell()
            log.seek(max(0, size - 200 * lines))
            text = log.read().decode(errors="replace")
        return "\n".join(text.splitlines()[-lines:])

    # ----- monitors -----

    def monitors(self):
        processes = []
        for name, definition in self.definitions.items():
            running = self.running.get(name)
            finished = self.finished.get(name, {})
            processes.append({
                "name": name, "label": definition["label"], "command": definition["command"],
                "cwd": definition["cwd"], "env": definition["env"], "running": running is not None,
                "pid": running["pid"] if running else None,
                "started_at": running["started_at"] if running else None,
                "adopted": bool(running) and "popen" not in running,
                "stopping": name in self.stopping, "desired": bool(self.desired.get(name)),
                "exit_code": finished.get("exit_code"), "exited_at": finished.get("exited_at"),
                "unexpected_exit": bool(finished.get("unexpected")),
            })
        return {"processes": {"processes": processes,
                              "allowed_dirs": [str(path) for path in allowed_dirs()],
                              "log_dir": str(log_dir())}}

    def status(self):
        if any(info.get("unexpected") for info in self.finished.values()):
            return DeviceStatus.CRITICAL
        return DeviceStatus.HEALTHY


def create_device():
    return ProcessDevice()
