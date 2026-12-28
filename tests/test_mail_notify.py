"""Mail notification plugin against a minimal in-process SMTP server."""
import asyncio
import email
import email.policy
import socketserver
import threading

import pytest

import operation_log
from devices.mail_notify.plugin import MailNotifyDevice


class SMTPHandler(socketserver.StreamRequestHandler):
    def reply(self, line):
        self.wfile.write((line + "\r\n").encode())

    def handle(self):
        self.reply("220 fake ESMTP")
        mail = {"rcpt": []}
        while line := self.rfile.readline():
            command = line.decode().strip()
            verb = command.split(" ", 1)[0].upper()
            if verb in ("EHLO", "HELO"):
                self.reply("250 fake")
            elif verb == "MAIL":
                mail["from"] = command
                self.reply("250 ok")
            elif verb == "RCPT":
                mail["rcpt"].append(command)
                self.reply("250 ok")
            elif verb == "DATA":
                self.reply("354 go")
                data = []
                while (chunk := self.rfile.readline()) not in (b".\r\n", b""):
                    data.append(chunk)
                mail["data"] = b"".join(data).decode()
                self.server.mails.append(mail)
                mail = {"rcpt": []}
                self.reply("250 queued")
            elif verb == "QUIT":
                self.reply("221 bye")
                return
            else:
                self.reply("250 ok")


@pytest.fixture
def smtp():
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), SMTPHandler)
    server.mails = []
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture(autouse=True)
def log_db(tmp_path, monkeypatch):
    monkeypatch.setenv("NODE_DB", str(tmp_path / "node.sqlite3"))


def notifier(smtp, **extra):
    device = MailNotifyDevice()
    device.own_id = "root:mail"
    device.apply({"enabled": True, "smtp_host": "127.0.0.1", "smtp_port": smtp.server_address[1],
                  "sender": "metis@example.org", "recipients": "a@example.org\nb@example.org",
                  "delay_sec": 0, "cooldown_sec": 0, **extra})
    return device


def device(state="healthy", connected=True, monitors=None, title="Dev"):
    return {"connected": connected, "state": state, "plugin": {"title": title}, "monitors": monitors or {}}


def parse(mail):
    return email.message_from_string(mail["data"], policy=email.policy.default)


def subjects(smtp):
    return [str(parse(mail)["Subject"]) for mail in smtp.mails]


def body(smtp, index=-1):
    return parse(smtp.mails[index]).get_content()


def test_settings_validation_and_password(smtp):
    unit = notifier(smtp, username="user", password="Hunter2!")
    assert "Hunter2!" not in repr(unit.monitors())
    assert unit.monitors()["notify"]["password_set"] is True
    asyncio.run(unit.operate("configure", {"cooldown_sec": 60}))  # blank password keeps the stored one
    assert unit.password == "Hunter2!"
    with pytest.raises(ValueError):
        unit.apply({"recipients": ["not an address"]})
    with pytest.raises(ValueError):
        unit.apply({"security": "tls13"})
    with pytest.raises(ValueError):
        MailNotifyDevice().apply({"enabled": True})  # nothing to send to
    schema = unit.manifest["operations"]["configure"]["parameters"]
    assert "password" in operation_log.write_only(schema)


def test_state_changes_are_mailed_once_and_recovery_follows(smtp):
    unit = notifier(smtp)
    unit.observe({"A:x": device("critical"), "A:y": device()}, "root:mail")
    assert smtp.mails == []  # already wrong at start: not news
    unit.observe({"A:x": device(), "A:y": device()}, "root:mail")
    unit.observe({"A:x": device(), "A:y": device("critical")}, "root:mail")
    assert subjects(smtp) == ["[METIS] CRITICAL: A:y"]
    unit.observe({"A:x": device(), "A:y": device("critical")}, "root:mail")
    assert len(smtp.mails) == 1
    unit.observe({"A:x": device(), "A:y": device()}, "root:mail")
    assert subjects(smtp)[-1] == "[METIS] 復旧: A:y"
    assert len(smtp.mails[0]["rcpt"]) == 2


def test_disconnect_of_many_devices_is_one_mail(smtp):
    unit = notifier(smtp)
    catalog = {f"B:d{i}": device() for i in range(5)}
    unit.observe(catalog, "root:mail")
    unit.observe({key: device(connected=False) for key in catalog}, "root:mail")
    assert subjects(smtp) == ["[METIS] 接続断: B:d0 ほか 4 件"]
    assert body(smtp).count("接続が切れています") == 5


def test_delay_and_cooldown(smtp):
    unit = notifier(smtp, delay_sec=3600)
    unit.observe({"A:x": device()}, "root:mail")
    unit.observe({"A:x": device("unknown")}, "root:mail")
    unit.observe({"A:x": device()}, "root:mail")  # back before the delay: nothing sent
    assert smtp.mails == []
    unit.apply({"delay_sec": 0, "cooldown_sec": 3600})
    for state in ("critical", "healthy", "critical", "healthy"):
        unit.observe({"A:x": device(state)}, "root:mail")
    assert subjects(smtp) == ["[METIS] CRITICAL: A:x", "[METIS] 復旧: A:x"]
    assert any("クールダウン" in item["outcome"] for item in unit.history)


def test_failed_job_is_mailed(smtp):
    unit = notifier(smtp)
    job = {"id": "j1", "operation": "auto_run_change", "status": "running", "message": ""}
    unit.observe({"C:daq": device(monitors={"nestdaq": {"job": job}})}, "root:mail")
    failed = {**job, "status": "failed", "message": "INITIALIZING TASK のまま止まっています"}
    unit.observe({"C:daq": device(monitors={"nestdaq": {"job": failed}})}, "root:mail")
    unit.observe({"C:daq": device(monitors={"nestdaq": {"job": failed}})}, "root:mail")
    assert subjects(smtp) == ["[METIS] C:daq の auto_run_change が失敗"]
    assert "INITIALIZING TASK" in body(smtp)


def test_watch_list_and_disabled(smtp):
    unit = notifier(smtp, watch=["A"])
    unit.observe({"A:x": device(), "B:y": device()}, "root:mail")
    unit.observe({"A:x": device(), "B:y": device("critical")}, "root:mail")
    assert smtp.mails == []
    unit.apply({"enabled": False, "watch": []})
    unit.observe({"A:x": device("critical"), "B:y": device("critical")}, "root:mail")
    assert smtp.mails == [] and "無効" in unit.history[0]["outcome"]


def test_send_failure_is_reported_not_retried(smtp):
    unit = notifier(smtp, smtp_port=1, password="Hunter2!")
    with pytest.raises(ConnectionError):
        asyncio.run(unit.operate("send_test", {}))
    assert unit.last_error and unit.status().value == "warning"
    assert "Hunter2!" not in unit.last_error
    unit.apply({"smtp_port": smtp.server_address[1]})
    assert asyncio.run(unit.operate("send_test", {}))["sent_to"] == ["a@example.org", "b@example.org"]
    assert unit.last_error == "" and len(smtp.mails) == 1


def test_root_node_mails_when_a_child_node_goes_away(smtp, tmp_path):
    from tests.test_tree import NodeProcess, http, wait_for
    root = NodeProcess(tmp_path, "A")
    child = NodeProcess(tmp_path, "D")
    try:
        root.configure(node_id="A", management_plugins={"mail": "mail_notify"})
        child.configure(node_id="D", parent_ws=root.ws, device_plugin="counter", device_instances=["counter"])
        wait_for(lambda: root.devices().get("D:counter", {}).get("connected"))
        status, body = http("POST", root.url + "/api/devices/A:mail/operations", {"operation": "configure", "parameters": {
            "enabled": True, "smtp_host": "127.0.0.1", "smtp_port": smtp.server_address[1], "password": "Hunter2!",
            "sender": "metis@example.org", "recipients": ["a@example.org"], "delay_sec": 0}})
        assert status == 200, body
        status, entries = http("GET", root.url + "/api/operation-log?device_id=A:mail")
        assert entries and "Hunter2!" not in repr(entries)
        child.stop()
        wait_for(lambda: smtp.mails, timeout=20)
        assert subjects(smtp) == ["[METIS] 接続断: D:counter"]
    finally:
        root.stop()
        if child.process.poll() is None:
            child.stop()
