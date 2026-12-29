"""Mail notification: tell people by mail when something in the tree goes wrong.

A management plugin, normally on the root node, that watches every device the
node can see (its own and its descendants') and sends one mail when

* a device's state becomes critical or unknown,
* a device disconnects (its node, or a node between, lost its connection), or
* a background job published by a plugin fails. Plugins publish jobs as a
  ``job`` entry ({"id", "operation", "status", "message"}) in any monitor, as
  NestDAQ does for run start/stop and auto run.

A problem must last ``delay_sec`` before it is mailed, so a short reconnect
sends nothing, and the same device and kind is mailed at most once per
``cooldown_sec``. A recovery mail follows a problem mail when the device is
healthy again. Sending is tried once: a failure is shown and logged, never
retried, like every other operation that cannot reach its target.

At RCNP mail goes through the site relay on port 25 without authentication,
from a host the firewall allows. A provider such as Google's SMTP (587,
STARTTLS, app password) works through the same settings.
"""
import asyncio
import fnmatch
import logging
import re
import smtplib
import ssl
from collections import deque
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from time import monotonic

import operation_log
from devices.base import BaseDevice, DeviceStatus

LOG = logging.getLogger("metis.mail_notify")
SECURITY = ("none", "starttls", "ssl")
BAD_STATES = {"critical", "unknown"}
ADDRESS = re.compile(r"[^@\s<>\"',;]+@[^@\s<>\"',;]+")
SEND_TIMEOUT = 15
HISTORY = 30


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def local_time(iso=None):
    moment = datetime.fromisoformat(iso) if iso else datetime.now(timezone.utc)
    return moment.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def jobs_in(monitors):
    """Yield (monitor name, job) for every published job entry."""
    if not isinstance(monitors, dict):
        return
    for name, value in monitors.items():
        job = value.get("job") if isinstance(value, dict) else None
        if isinstance(job, dict) and isinstance(job.get("id"), str) and isinstance(job.get("status"), str):
            yield name, job


class MailNotifyDevice(BaseDevice):
    def __init__(self):
        super().__init__(__file__)
        self.enabled = False
        self.smtp_host = ""
        self.smtp_port = 25
        self.security = "none"
        self.username = ""
        self.password = ""
        self.sender = ""
        self.recipients = []
        self.cooldown_sec = 300
        self.delay_sec = 30
        self.watch = []  # device ID patterns; empty means every device
        self.notify_recovery = True
        self.subject_prefix = "[METIS]"
        self.own_id = None
        self.baseline = False  # the first look only records what is already wrong
        self.problems = {}  # (device, kind) -> {"since", "detail", "sent"}
        self.last_sent = {}  # (device, kind) -> monotonic time of the last problem mail
        self.seen_jobs = {}  # device -> job IDs already looked at
        self.history = deque(maxlen=HISTORY)
        self.last_error = ""
        self.sending = set()

    # ----- settings -----

    def settings(self):
        return {"enabled": self.enabled, "smtp_host": self.smtp_host, "smtp_port": self.smtp_port,
                "security": self.security, "username": self.username, "password": self.password,
                "sender": self.sender, "recipients": self.recipients, "cooldown_sec": self.cooldown_sec,
                "delay_sec": self.delay_sec, "watch": self.watch, "notify_recovery": self.notify_recovery,
                "subject_prefix": self.subject_prefix}

    def restore_settings(self, settings):
        self.apply(settings, keep_password=False)

    def apply(self, values, keep_password=True):
        current = self.settings()
        merged = {**current, **values}
        if keep_password and not values.get("password"):
            merged["password"] = current["password"]  # blank keeps the stored one
        host = str(merged["smtp_host"]).strip()
        if len(host) > 255 or any(c.isspace() for c in host):
            raise ValueError("SMTP サーバー名が不正です")
        port = merged["smtp_port"]
        if isinstance(port, bool) or not isinstance(port, int) or not 0 < port < 65536:
            raise ValueError("ポート番号は 1〜65535 です")
        if merged["security"] not in SECURITY:
            raise ValueError("暗号化は none, starttls, ssl のいずれかです")
        sender = str(merged["sender"]).strip()
        if sender and not ADDRESS.fullmatch(sender):
            raise ValueError("差出人のアドレスが不正です")
        recipients = merged["recipients"]
        if isinstance(recipients, str):
            recipients = re.split(r"[\s,;]+", recipients)
        recipients = [item.strip() for item in recipients if isinstance(item, str) and item.strip()]
        if len(recipients) > 50 or any(not ADDRESS.fullmatch(item) for item in recipients):
            raise ValueError("宛先は 1 行に 1 アドレス、50 件までです")
        for key, low, high in (("cooldown_sec", 0, 86400), ("delay_sec", 0, 3600)):
            value = merged[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
                raise ValueError(f"{key} は {low}〜{high} 秒です")
        watch = merged["watch"]
        if isinstance(watch, str):
            watch = watch.split()
        watch = [item.strip() for item in watch if isinstance(item, str) and item.strip()]
        if len(watch) > 100 or any(len(item) > 201 for item in watch):
            raise ValueError("監視対象は 100 件までです")
        enabled = bool(merged["enabled"])
        if enabled and not (host and sender and recipients):
            raise ValueError("有効にするには SMTP サーバー、差出人、宛先が必要です")
        for key in ("username", "password", "subject_prefix"):
            if not isinstance(merged[key], str) or len(merged[key]) > 255:
                raise ValueError(f"{key} が不正です")
        self.enabled, self.smtp_host, self.smtp_port, self.security = enabled, host, port, merged["security"]
        self.username, self.password = merged["username"].strip(), merged["password"]
        self.sender, self.recipients = sender, recipients
        self.cooldown_sec, self.delay_sec = merged["cooldown_sec"], merged["delay_sec"]
        self.watch, self.notify_recovery = watch, bool(merged["notify_recovery"])
        self.subject_prefix = merged["subject_prefix"].strip()

    # ----- operations -----

    async def operate(self, name, parameters):
        if name == "configure":
            self.apply(parameters)
            return {key: value for key, value in self.settings().items() if key != "password"}
        if name == "send_test":
            if not (self.smtp_host and self.sender and self.recipients):
                raise ValueError("SMTP サーバー、差出人、宛先を先に設定してください")
            body = ("METIS のメール通知のテストです。\n"
                    f"送信ノード: {self.own_id}\n送信時刻: {local_time()}\n"
                    f"SMTP: {self.smtp_host}:{self.smtp_port} ({self.security})\n")
            await self.send("テスト", body, kind="test", device_id="")
            if self.last_error:
                raise ConnectionError(self.last_error)
            return {"sent_to": self.recipients}
        raise ValueError("unsupported operation")

    # ----- watching -----

    def watched(self, device_id):
        if device_id == self.own_id:
            return False
        return not self.watch or any(fnmatch.fnmatchcase(device_id, item) or device_id == item
                                     or device_id.startswith(item + ":") for item in self.watch)

    def observe(self, catalog, own_id):
        self.own_id = own_id
        now = monotonic()
        current = {}
        for device_id, info in catalog.items():
            if not self.watched(device_id) or not isinstance(info, dict):
                continue
            title = (info.get("plugin") or {}).get("title", "")
            if not info.get("connected"):
                current[(device_id, "disconnected")] = (title, "接続が切れています（そのノードか途中のノードとの接続断）")
            elif info.get("state") in BAD_STATES:
                current[(device_id, info["state"])] = (title, f"デバイスの状態が {info['state']} です")
            seen = self.seen_jobs.setdefault(device_id, set())
            for monitor, job in jobs_in(info.get("monitors")):
                if job["id"] in seen or job["status"] in ("running", "accepted"):
                    continue
                seen.add(job["id"])
                if len(seen) > 100:
                    seen.clear()
                    seen.add(job["id"])
                if self.baseline and job["status"] == "failed":
                    self.job_failed(device_id, title, job)
        first = not self.baseline
        self.baseline = True
        due, recovered = [], []
        for key, (title, detail) in current.items():
            problem = self.problems.setdefault(key, {"since": now, "at": utc_now(), "title": title,
                                                     "detail": detail, "sent": first})
            if not problem["sent"] and now - problem["since"] >= self.delay_sec:
                problem["sent"] = True
                if now - self.last_sent.get(key, -1e12) >= self.cooldown_sec:
                    self.last_sent[key] = now
                    problem["mailed"] = True
                    due.append((key, problem))
                else:
                    self.remember(key[0], key[1], "クールダウン中のため送信しませんでした")
        for key in [key for key in self.problems if key not in current]:
            problem = self.problems.pop(key)
            # A device that left the catalog was removed, not repaired: say nothing.
            if key[0] in catalog and problem.get("mailed") and self.notify_recovery:
                recovered.append((key, problem))
        # One mail per look, however many devices: a node that disconnects
        # with twenty devices below it sends one mail, not twenty.
        if due:
            self.problem_mail(due)
        if recovered:
            self.recovery_mail(recovered)

    def job_failed(self, device_id, title, job):
        key = (device_id, f"job:{job.get('operation', '')}")
        now = monotonic()
        if now - self.last_sent.get(key, -1e12) < self.cooldown_sec:
            self.remember(device_id, key[1], "クールダウン中のため送信しませんでした")
            return
        self.last_sent[key] = now
        name = job.get("operation") or "ジョブ"
        body = (f"{device_id}（{title}）のジョブ {name} が失敗しました。\n\n"
                f"内容: {job.get('message') or '（メッセージなし）'}\n"
                f"開始: {local_time(job['started_at']) if job.get('started_at') else '—'}\n"
                f"終了: {local_time(job['finished_at']) if job.get('finished_at') else '—'}\n\n"
                "METIS は自動では再試行しません。画面で状態を確認し、必要な操作をしてください。\n")
        self.schedule(f"{device_id} の {name} が失敗", body, kind=key[1], device_id=device_id)

    LABELS = {"disconnected": "接続断", "critical": "CRITICAL", "unknown": "UNKNOWN"}

    @staticmethod
    def subject_for(items, label):
        names = [device_id for (device_id, _), _ in items]
        return f"{label}: {names[0]}" + (f" ほか {len(names) - 1} 件" if len(names) > 1 else "")

    def problem_mail(self, items):
        kinds = {kind for (_, kind), _ in items}
        label = self.LABELS[next(iter(kinds))] if len(kinds) == 1 else "異常"
        lines = [f"- {device_id}（{problem['title']}）: {problem['detail']}　発生 {local_time(problem['at'])}"
                 for (device_id, _), problem in items]
        body = ("次のデバイスで異常が続いています（" + f"{self.delay_sec:g} 秒以上）。\n\n" + "\n".join(lines) + "\n\n"
                + ("復旧したらお知らせします。" if self.notify_recovery else "復旧は画面で確認してください。")
                + "\nMETIS は自動では再試行しません。\n")
        device = items[0][0][0] if len(items) == 1 else ""
        self.schedule(self.subject_for(items, label), body, kind="/".join(sorted(kinds)), device_id=device)

    def recovery_mail(self, items):
        lines = [f"- {device_id}（{problem['title']}）: {self.LABELS[kind]} から復旧　発生 {local_time(problem['at'])}"
                 for (device_id, kind), problem in items]
        body = "次のデバイスは復旧しました。\n\n" + "\n".join(lines) + f"\n\n確認時刻: {local_time()}\n"
        device = items[0][0][0] if len(items) == 1 else ""
        self.schedule(self.subject_for(items, "復旧"), body, kind="recovered", device_id=device)

    # ----- sending -----

    def remember(self, device_id, kind, outcome, subject=""):
        self.history.appendleft({"at": utc_now(), "device_id": device_id, "kind": kind,
                                 "subject": subject, "outcome": outcome})

    def schedule(self, subject, body, *, kind, device_id):
        if not self.enabled:
            self.remember(device_id, kind, "通知が無効のため送信しませんでした", subject)
            return
        try:
            task = asyncio.get_running_loop().create_task(self.send(subject, body, kind=kind, device_id=device_id))
        except RuntimeError:  # no loop (unit use): send synchronously
            asyncio.run(self.send(subject, body, kind=kind, device_id=device_id))
            return
        self.sending.add(task)
        task.add_done_callback(self.sending.discard)

    def message(self, subject, body):
        mail = EmailMessage()
        mail["Subject"] = f"{self.subject_prefix} {subject}".strip()
        mail["From"] = self.sender
        mail["To"] = ", ".join(self.recipients)
        mail["Date"] = formatdate(localtime=True)
        mail["Message-ID"] = make_msgid(domain=self.sender.rpartition("@")[2] or None)
        mail.set_content(body + f"\n-- \nMETIS {self.own_id or ''} のメール通知\n")
        return mail

    def deliver(self, mail):
        context = ssl.create_default_context()
        if self.security == "ssl":
            client = smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, timeout=SEND_TIMEOUT, context=context)
        else:
            client = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=SEND_TIMEOUT)
        with client:
            if self.security == "starttls":
                client.starttls(context=context)
            if self.username:
                client.login(self.username, self.password)
            client.send_message(mail)

    async def send(self, subject, body, *, kind, device_id):
        mail = self.message(subject, body)
        try:
            await asyncio.to_thread(self.deliver, mail)
        except (OSError, smtplib.SMTPException, ssl.SSLError) as exc:
            error = f"{type(exc).__name__}: {exc}"
            if self.password:
                error = error.replace(self.password, operation_log.MASK)
            self.last_error = f"{local_time()} {error}"
            self.remember(device_id, kind, f"送信失敗: {error}", subject)
            await self.log(subject, "failed", error)
            return
        self.last_error = ""
        self.remember(device_id, kind, f"送信しました（{len(self.recipients)} 件）", subject)
        await self.log(subject, "ok", f"宛先 {len(self.recipients)} 件")

    async def log(self, subject, outcome, detail):
        LOG.log(logging.INFO if outcome == "ok" else logging.WARNING, "mail %s %s %s", outcome, subject, detail)
        with_detail = f"{subject}: {detail}"
        try:
            await asyncio.to_thread(operation_log.record, "action", self.own_id or "mail_notify", "send_mail",
                                    None, outcome=outcome, detail=with_detail)
        except Exception:
            LOG.exception("could not record the mail in the operation log")

    # ----- monitor -----

    def history_kinds(self):
        return {"notify": "change"}

    def monitors(self):
        public = {key: value for key, value in self.settings().items() if key != "password"}
        problems = [{"device_id": device_id, "kind": kind, "since": problem["at"], "detail": problem["detail"],
                     "notified": problem["sent"]} for (device_id, kind), problem in self.problems.items()]
        return {"notify": {**public, "password_set": bool(self.password), "problems": problems,
                           "history": list(self.history), "last_error": self.last_error}}

    def status(self):
        if not self.enabled:
            return DeviceStatus.UNDEFINED
        return DeviceStatus.WARNING if self.last_error else DeviceStatus.HEALTHY


def create_device():
    return MailNotifyDevice()


create_device.management_plugin = True
