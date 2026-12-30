"""NestDAQ plugin against a real Redis server and simulated FairMQ processes."""
import json
import shutil
import urllib.request
import subprocess
import sys
import time

import pytest

from tests.test_tree import NodeProcess, ROOT, free_port, http, wait_for

pytestmark = pytest.mark.skipif(shutil.which("redis-server") is None, reason="redis-server is not installed")


@pytest.fixture
def redis_url(tmp_path):
    port = free_port()
    server = subprocess.Popen(["redis-server", "--port", str(port), "--save", "", "--appendonly", "no",
                               "--dir", str(tmp_path)], stdout=subprocess.DEVNULL)
    url = f"redis://127.0.0.1:{port}"
    wait_for(lambda: subprocess.run(["redis-cli", "-p", str(port), "ping"], capture_output=True,
                                    text=True).stdout.strip() == "PONG")
    yield url
    server.terminate()
    server.wait(10)


@pytest.fixture
def fake(redis_url):
    processes = []

    def start(*services, stuck=(), vanish=(), blind=(), late=0.0, ttl=10, anonymous=False):
        command = [sys.executable, "tests/fake_nestdaq.py", "--redis", redis_url + "/0",
                   "--metrics", redis_url + "/1", *services]
        for name in stuck:
            command += ["--stuck", name]
        for name in vanish:
            command += ["--vanish", name]
        for name in blind:
            command += ["--blind", name]
        command += ["--late", str(late), "--ttl", str(ttl)] + ["--anonymous"] * anonymous
        process = subprocess.Popen(command, cwd=ROOT)
        processes.append(process)
        return process
    yield start
    for process in processes:
        process.terminate()
        process.wait(10)


@pytest.fixture
def hooks(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    record = tmp_path / "hooks.txt"
    script = bin_dir / "hook.sh"
    script.write_text(f"#!/bin/sh\necho \"$METIS_HOOK $METIS_RUN_NUMBER $1\" >> {record}\necho ran $METIS_HOOK\n")
    script.chmod(0o755)
    failing = bin_dir / "fail.sh"
    failing.write_text("#!/bin/sh\necho broken\nexit 2\n")
    failing.chmod(0o755)
    monkeypatch.setenv("METIS_PROCESS_ALLOWED_DIRS", str(bin_dir))
    return {"script": str(script), "fail": str(failing), "record": record}


@pytest.fixture
def daq(tmp_path, redis_url, hooks):
    node = NodeProcess(tmp_path, "N")
    node.configure(node_id="N", device_plugin="nestdaq", device_instances=["daq"])
    status, body = operate(node, "configure", registry_url=redis_url + "/0", metrics_url=redis_url + "/1",
                           step_timeout=3)
    assert status == 200, body
    yield node
    node.stop()


def operate(node, operation, operator=None, **parameters):
    body = {"operation": operation, "parameters": parameters}
    if operator:
        body["operator"] = operator
    return http("POST", node.url + "/api/devices/N:daq/operations", body)


def monitor(node):
    """First value of the monitor's event stream: the current value."""
    url = node.url + "/api/devices/N:daq/monitors/nestdaq/events"
    with urllib.request.urlopen(url, timeout=10) as stream:
        for line in stream:
            if line.startswith(b"data: "):
                return json.loads(line[6:])
    raise AssertionError("no monitor value")


def counts(node):
    return {service["service"]: service["counts"] for service in monitor(node)["services"]}


def test_run_start_stop_and_operation_log(daq, fake):
    fake("Sampler=2", "Sink=1")
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 2}, "Sink": {"IDLE": 1}})
    assert daq.devices()["N:daq"]["state"] == "healthy"

    status, body = operate(daq, "start_run", operator="太郎", run_number=42)
    assert status == 200 and body["status"] == "accepted"
    wait_for(lambda: monitor(daq)["job"]["status"] == "succeeded")
    assert monitor(daq)["summary"] == "RUNNING"
    assert monitor(daq)["latest_run_number"] == 42
    # Metrics come through from the separate metrics database.
    sampler = wait_for(lambda: next((i for s in monitor(daq)["services"] if s["service"] == "Sampler"
                                     for i in s["instances"] if i["msg_out"]), None))
    assert sampler["msg_out"] > 0 and sampler["cpu"] > 0

    status, body = operate(daq, "start_run")
    assert status == 400 and "RUNNING" in body["detail"]

    status, body = operate(daq, "stop_run", operator="太郎")
    assert status == 200
    wait_for(lambda: monitor(daq)["job"]["status"] == "succeeded")
    assert monitor(daq)["summary"] == "IDLE"  # STOP → RESET TASK → RESET DEVICE, as metis_vue did
    assert wait_for(lambda: monitor(daq)["run_number"] == 43)

    log = http("GET", daq.url + "/api/operation-log?limit=200")[1]
    requests = [entry for entry in log if entry["kind"] == "request" and entry["operation"] in (
        "start_run", "stop_run")]
    assert [entry["operation"] for entry in requests] == ["stop_run", "start_run", "start_run"]
    assert requests[-1]["operator"] == "太郎" and requests[-1]["parameters"] == {"run_number": 42}
    assert requests[1]["outcome"] == "rejected"
    published = [entry["parameters"]["command"] for entry in log
                 if entry["kind"] == "action" and entry["operation"] == "publish"]
    assert published == ["RESET DEVICE", "RESET TASK", "STOP", "RUN", "INIT TASK", "CONNECT", "BIND", "INIT DEVICE"]


def test_stuck_process_fails_the_job_without_retry(daq, fake):
    fake("Sampler=2", stuck=["Sampler-1"])
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 2}})
    status, _ = operate(daq, "start_run")
    assert status == 200
    job = wait_for(lambda: monitor(daq)["job"] if monitor(daq)["job"]["status"] != "running" else None, timeout=20)
    assert job["status"] == "failed"
    assert "Sampler:Sampler-1=IDLE" in job["message"]
    assert wait_for(lambda: daq.devices()["N:daq"]["state"] == "warning")
    published = [entry for entry in http("GET", daq.url + "/api/operation-log")[1]
                 if entry["operation"] == "publish"]
    assert len(published) == 1  # INIT DEVICE only, no retry


def test_process_that_dies_mid_job_fails_it(daq, fake):
    fake("Sampler=2", "Sink=1", vanish=["Sampler-1"])
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 2}, "Sink": {"IDLE": 1}})
    assert operate(daq, "start_run")[0] == 200
    job = wait_for(lambda: monitor(daq)["job"] if monitor(daq)["job"]["status"] != "running" else None, timeout=20)
    assert job["status"] == "failed"
    assert "いなくなりました: Sampler:Sampler-1" in job["message"]


def test_run_number_and_topology_editing(daq, fake):
    status, body = operate(daq, "set_run_number", run_number=100)
    assert status == 200 and body == {"run_number": 100}
    assert operate(daq, "increment_run_number")[1] == {"run_number": 101}
    assert operate(daq, "set_run_number", run_number=-1)[0] == 400

    status, body = operate(daq, "set_endpoint", service="Sampler", channel="data",
                           options={"type": "push", "method": "bind", "autoSubChannel": False})
    assert status == 200, body
    assert operate(daq, "set_endpoint", service="Sink", channel="in",
                   options={"type": "pull", "method": "connect"})[0] == 200
    assert operate(daq, "set_endpoint", service="Sink", channel="in",
                   options={"type": "pull", "method": "connect", "bogus": "1"})[0] == 400
    assert operate(daq, "add_link", from_service="Sampler", from_channel="data",
                   to_service="Sink", to_channel="in")[0] == 200
    topology = wait_for(lambda: monitor(daq)["topology"] if monitor(daq)["topology"]["links"] else None)
    assert topology["links"] == [{"from_service": "Sampler", "from_channel": "data",
                                  "to_service": "Sink", "to_channel": "in"}]
    endpoint = next(e for e in topology["endpoints"] if e["service"] == "Sampler")
    assert endpoint["options"] == {"type": "push", "method": "bind", "autoSubChannel": "false"}
    port = int(daq_redis_port(daq))
    raw = subprocess.run(["redis-cli", "-p", str(port), "--raw", "keys", "daq_service:topology:*"],
                         capture_output=True, text=True).stdout.split()
    assert sorted(raw) == ["daq_service:topology:endpoint:Sampler:data", "daq_service:topology:endpoint:Sink:in",
                           "daq_service:topology:link:Sampler:data,Sink:in"]
    assert operate(daq, "delete_link", from_service="Sampler", from_channel="data",
                   to_service="Sink", to_channel="in")[0] == 200
    assert operate(daq, "delete_endpoint", service="Sink", channel="in")[0] == 200
    assert wait_for(lambda: len(monitor(daq)["topology"]["endpoints"]) == 1)


def daq_redis_port(node):
    return monitor(node)["registry_url"].rsplit(":", 1)[1].split("/")[0]


def test_unreachable_redis_is_reported(tmp_path):
    node = NodeProcess(tmp_path, "N")
    try:
        node.configure(node_id="N", device_plugin="nestdaq", device_instances=["daq"])
        status, _ = operate(node, "configure", registry_url=f"redis://127.0.0.1:{free_port()}/0", metrics_url="")
        assert status == 200
        wait_for(lambda: "Redis に接続できません" in monitor(node)["error"])
        assert node.devices()["N:daq"]["state"] == "unknown"
        status, body = operate(node, "start_run")
        assert status == 503
        log = http("GET", node.url + "/api/operation-log")[1]
        assert log[0]["operation"] == "start_run" and log[0]["outcome"] == "unreachable"
    finally:
        node.stop()


def test_pre_and_post_scripts(daq, fake, hooks, redis_url):
    fake("Sampler=1")
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 1}})
    for name in ("pre_start", "post_start", "pre_stop", "post_stop"):
        status, body = operate(daq, "set_hook", name=name, command=f"{hooks['script']} '{name} arg'")
        assert status == 200, body
    status, body = operate(daq, "set_hook", name="pre_start", command="/bin/echo outside")
    assert status == 400 and "許可されたディレクトリ" in body["detail"]
    # Stored under the keys the earlier metis_vue controller used.
    port = redis_url.rsplit(":", 1)[1]
    stored = subprocess.run(["redis-cli", "-p", port, "get", "run_info:pre_start_script"],
                            capture_output=True, text=True).stdout.strip()
    assert stored == f"{hooks['script']} 'pre_start arg'"
    assert operate(daq, "set_run_comment", comment="beam test")[0] == 200

    # A snapshot device that cannot be reached is reported but does not stop the run.
    assert operate(daq, "configure", snapshot_devices=["X:missing"], snapshot_stages=["pre_start"])[0] == 200
    assert operate(daq, "start_run", run_number=7)[0] == 200
    wait_for(lambda: monitor(daq)["job"]["status"] == "succeeded")
    assert "pre_start のスケーラー記録: X:missing" in monitor(daq)["job"]["message"]
    recorded = operate(daq, "list_snapshots", run_number=7)[1]["snapshots"]
    assert [entry["stage"] for entry in recorded] == ["pre_start"] and recorded[0]["status"] == -1
    assert operate(daq, "stop_run")[0] == 200
    wait_for(lambda: monitor(daq)["job"]["status"] == "succeeded" and monitor(daq)["job"]["operation"] == "stop_run")
    assert hooks["record"].read_text().splitlines() == [
        "pre_start 7 pre_start arg", "post_start 7 post_start arg", "pre_stop 7 pre_stop arg",
        "post_stop 7 post_stop arg"]
    assert monitor(daq)["run_comment"] == "beam test"

    # A failing pre-start stops the sequence before any state change command.
    assert operate(daq, "set_hook", name="pre_start", command=hooks["fail"])[0] == 200
    assert operate(daq, "start_run")[0] == 200
    job = wait_for(lambda: (lambda job: job if job["operation"] == "start_run" and job["status"] != "running"
                            else None)(monitor(daq)["job"]))
    assert job["status"] == "failed" and "終了コード 2" in job["message"]
    assert wait_for(lambda: monitor(daq)["daq_error_status"] == "script_error:run_info:pre_start_script")
    assert counts(daq) == {"Sampler": {"IDLE": 1}}
    log = http("GET", daq.url + "/api/operation-log?limit=200")[1]
    hook_entries = [entry for entry in log if entry["operation"] == "hook"]
    assert hook_entries[0]["outcome"] == "failed" and "broken" in hook_entries[0]["detail"]


def redis_cli(redis_url, *args):
    port = redis_url.rsplit(":", 1)[1]
    return subprocess.run(["redis-cli", "-p", port, *args], capture_output=True, text=True, check=True).stdout.strip()


def test_auto_run_change_and_heartbeat_frames(daq, fake, redis_url, tmp_path):
    fake("Sampler=1", "Sink=1")
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 1}, "Sink": {"IDLE": 1}})
    assert operate(daq, "configure", auto_run_seconds=10)[0] == 400  # at least a minute
    assert operate(daq, "start_run", run_number=100)[0] == 200
    wait_for(lambda: monitor(daq)["job"]["status"] == "succeeded")
    assert operate(daq, "configure", auto_run_enabled=True, auto_run_seconds=60)[0] == 200
    time.sleep(1)
    assert monitor(daq)["job"]["operation"] == "start_run"  # not due yet

    # Pretend the run started two minutes ago: the plugin stops it and starts the next one.
    redis_cli(redis_url, "set", "run_info:run_start_unix_time", str(int(time.time()) - 120))
    wait_for(lambda: monitor(daq)["job"]["operation"] == "auto_run_change"
             and monitor(daq)["job"]["status"] == "succeeded", timeout=30)
    value = monitor(daq)
    assert value["latest_run_number"] == 101 and value["summary"] == "RUNNING" and value["auto_run_enabled"]
    assert int(value["run_start_unix_time"]) > time.time() - 30

    # A heartbeat-frame board that cannot be reached fails the change; auto run turns itself off.
    assert operate(daq, "configure", hbf_devices=["X:clockroot"])[0] == 200
    redis_cli(redis_url, "set", "run_info:run_start_unix_time", str(int(time.time()) - 120))
    wait_for(lambda: monitor(daq)["job"]["status"] == "failed", timeout=30)
    value = monitor(daq)
    assert value["job"]["operation"] == "auto_run_change" and "heartbeat frame ON: X:clockroot" in value["job"]["message"]
    assert value["summary"] == "RUNNING"
    wait_for(lambda: monitor(daq)["daq_error_status"] == "hbf_error")
    assert value["auto_run_enabled"] is False
    time.sleep(1.5)
    assert monitor(daq)["job"]["status"] == "failed"  # never retried
    log = http("GET", daq.url + "/api/operation-log?limit=300")[1]
    hbf = [entry["detail"] for entry in log if entry["operation"] == "hbf"]
    assert hbf[0].startswith("ON X:clockroot") and hbf[1].startswith("OFF X:clockroot")
    # The node saved the setting the plugin changed itself.
    daq.stop()
    again = NodeProcess(tmp_path, "N")
    try:
        value = wait_for(lambda: monitor(again))
        assert value["auto_run_enabled"] is False and value["hbf_devices"] == ["X:clockroot"]
    finally:
        again.stop()


def test_device_parameters(daq, fake, redis_url):
    fake("Sampler=2")
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 2}})
    # Parameters live in their own database, as in nestdaq's mq-param.sh (db 2).
    assert operate(daq, "configure", parameters_url=redis_url + "/2")[0] == 200
    redis_cli(redis_url, "-n", "2", "hset", "parameters:Sampler", "rate", "2")
    redis_cli(redis_url, "-n", "2", "config", "set", "notify-keyspace-events", "")
    value = wait_for(lambda: (lambda v: v if v["parameters"] else None)(monitor(daq)))
    assert value["parameters"] == [{"name": "Sampler", "key": "parameters:Sampler", "type": "hash",
                                    "fields": {"rate": "2"}, "value": None}]
    assert value["parameter_notifications"] is False

    status, body = operate(daq, "set_parameter", name="Sampler-1", field="text", value="Hello")
    assert status == 200 and body["created"] and body["key"] == "parameters:Sampler-1"
    assert redis_cli(redis_url, "-n", "2", "hget", "parameters:Sampler-1", "text") == "Hello"
    assert operate(daq, "set_parameter", name="Sampler-1", field="password", value="Hunter2!")[0] == 200
    assert operate(daq, "set_parameter", name="bad name", field="x", value="1")[0] == 400
    assert operate(daq, "set_parameter", name="Sampler", field="has space", value="1")[0] == 400
    shown = next(entry for entry in monitor(daq)["parameters"] if entry["name"] == "Sampler-1")
    assert shown["fields"] == {"password": "***", "text": "Hello"}
    log = http("GET", daq.url + "/api/operation-log?limit=50")[1]
    assert "Hunter2!" not in json.dumps(log)
    assert any(entry["detail"] == "HSET parameters:Sampler-1 text Hello" for entry in log)

    status, body = operate(daq, "enable_keyspace_notifications")
    assert status == 200 and body["notifications"] is True
    assert "K" in redis_cli(redis_url, "-n", "2", "config", "get", "notify-keyspace-events")
    assert operate(daq, "delete_parameter", name="Sampler-1", field="text")[0] == 200
    assert operate(daq, "delete_parameter", name="Sampler-1", field="text")[0] == 400
    redis_cli(redis_url, "-n", "2", "set", "parameters:Plain", "a")
    status, body = operate(daq, "set_parameter", name="Plain", field="x", value="1")
    assert status == 400 and "ハッシュ" in body["detail"]  # only hashes are edited


def test_reset_to_idle_after_a_failed_start(daq, fake):
    fake("Sampler=2", "Sink=1", stuck=["Sampler-1"])
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 2}, "Sink": {"IDLE": 1}})
    assert operate(daq, "start_run")[0] == 200
    wait_for(lambda: monitor(daq)["job"]["status"] == "failed", timeout=20)
    assert counts(daq) == {"Sampler": {"INITIALIZED": 1, "IDLE": 1}, "Sink": {"INITIALIZED": 1}}
    status, body = operate(daq, "reset_to_idle")
    assert status == 200 and body["status"] == "accepted"
    job = wait_for(lambda: monitor(daq)["job"] if monitor(daq)["job"]["status"] != "running" else None, timeout=20)
    assert job["operation"] == "reset_to_idle" and job["status"] == "succeeded", job
    assert counts(daq) == {"Sampler": {"IDLE": 2}, "Sink": {"IDLE": 1}}
    published = [entry["parameters"] for entry in http("GET", daq.url + "/api/operation-log?limit=50")[1]
                 if entry["operation"] == "publish"]
    # one RESET DEVICE per instance that could take it; the stuck Sampler-1 got nothing
    assert sorted(p["instances"][0] for p in published if p["command"] == "RESET DEVICE") == \
        ["Sampler:Sampler-0", "Sink:Sink-0"]


def finished(node, operation):
    """The job of this operation once it is no longer running."""
    def look():
        job = monitor(node)["job"]
        return job if job and job["operation"] == operation and job["status"] != "running" else None
    return wait_for(look, timeout=20)


def published(node):
    log = http("GET", node.url + "/api/operation-log?limit=200")[1]
    return [entry["parameters"]["command"] for entry in reversed(log)
            if entry["kind"] == "action" and entry["operation"] == "publish"]


@pytest.fixture
def linked(daq):
    """Sampler:out (bind) → Builder:in (connect)."""
    for service, channel, kind, method in (("Sampler", "out", "push", "bind"), ("Builder", "in", "pull", "connect")):
        assert operate(daq, "set_endpoint", service=service, channel=channel,
                       options={"type": kind, "method": method})[0] == 200
    assert operate(daq, "add_link", from_service="Sampler", from_channel="out",
                   to_service="Builder", to_channel="in")[0] == 200
    return daq


def test_connect_waits_until_every_address_is_known(linked, fake, redis_url):
    fake("Sampler=2", "Builder=2", late=1.0)
    wait_for(lambda: counts(linked) == {"Sampler": {"IDLE": 2}, "Builder": {"IDLE": 2}})
    assert operate(linked, "start_run", run_number=1)[0] == 200
    wait_for(lambda: "接続先アドレス" in monitor(linked)["job"]["step"])
    assert published(linked) == ["INIT DEVICE", "BIND"]  # everybody shows BOUND, but CONNECT is held back
    assert finished(linked, "start_run")["status"] == "succeeded"
    assert published(linked) == ["INIT DEVICE", "BIND", "CONNECT", "INIT TASK", "RUN"]
    assert operate(linked, "stop_run")[0] == 200
    assert finished(linked, "stop_run")["status"] == "succeeded"
    assert redis_cli(redis_url, "keys", "daq_service:Sampler:*:channel:*") == ""


def test_overlooked_peer_stops_the_start_before_connecting(linked, fake):
    fake("Sampler=2", "Builder=2", blind=["Builder-1"])
    wait_for(lambda: counts(linked) == {"Sampler": {"IDLE": 2}, "Builder": {"IDLE": 2}})
    assert operate(linked, "start_run")[0] == 200
    job = finished(linked, "start_run")
    assert job["status"] == "failed" and "Builder:Builder-1=in の相手 Sampler-0 が抜けている" in job["message"]
    assert published(linked) == ["INIT DEVICE"]
    # Asking again does not slip past the check with the same wrong peers.
    assert operate(linked, "start_run")[0] == 200
    wait_for(lambda: monitor(linked)["job"]["id"] != job["id"])
    assert "Sampler-0 が抜けている" in finished(linked, "start_run")["message"]
    assert published(linked) == ["INIT DEVICE"]
    assert operate(linked, "reset_to_idle")[0] == 200
    assert finished(linked, "reset_to_idle")["status"] == "succeeded"


def test_start_waits_for_what_a_killed_process_left(linked, fake, redis_url):
    fake("Sampler=1", "Builder=1")
    wait_for(lambda: counts(linked) == {"Sampler": {"IDLE": 1}, "Builder": {"IDLE": 1}})
    left = "daq_service:Sampler:Sampler-0:channel:out:peer"
    redis_cli(redis_url, "rpush", left, "daq_service:Builder:Builder-0:channel:in")
    redis_cli(redis_url, "expire", left, "2")
    assert operate(linked, "start_run")[0] == 200
    assert finished(linked, "start_run")["status"] == "succeeded"

    assert operate(linked, "stop_run")[0] == 200
    assert finished(linked, "stop_run")["status"] == "succeeded"
    redis_cli(redis_url, "rpush", left, "daq_service:Builder:Builder-0:channel:in")  # never expires
    assert operate(linked, "start_run")[0] == 200
    job = finished(linked, "start_run")
    assert job["status"] == "failed" and "Sampler:Sampler-0=前回の接続情報が残っている" in job["message"]


def test_missing_ip_refuses_a_start_and_keeps_an_auto_run_going(daq, fake, redis_url):
    fake("Sampler=1", "Sink=1", anonymous=True)  # nothing tells METIS whose address it would restore
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 1}, "Sink": {"IDLE": 1}})
    health = "daq_service:Sampler:Sampler-0:health"
    redis_cli(redis_url, "hdel", health, "hostIp")
    assert wait_for(lambda: monitor(daq)["without_ip"]) == ["Sampler:Sampler-0"]
    assert wait_for(lambda: daq.devices()["N:daq"]["state"] == "warning")
    assert operate(daq, "start_run", run_number=5)[0] == 200
    job = finished(daq, "start_run")
    assert job["status"] == "failed" and "Sampler:Sampler-0" in job["message"] and published(daq) == []
    assert monitor(daq)["run_number"] is None  # refused before anything was written

    redis_cli(redis_url, "hset", health, "hostIp", "127.0.0.1")
    assert operate(daq, "start_run", run_number=5)[0] == 200
    wait_for(lambda: monitor(daq)["summary"] == "RUNNING" and monitor(daq)["job"]["status"] == "succeeded")
    redis_cli(redis_url, "hdel", health, "hostIp")
    assert operate(daq, "configure", auto_run_enabled=True, auto_run_seconds=60)[0] == 200
    wait_for(lambda: monitor(daq)["without_ip"])
    redis_cli(redis_url, "set", "run_info:run_start_unix_time", str(int(time.time()) - 120))
    job = finished(daq, "auto_run_change")
    assert job["status"] == "failed" and "ランは止めずに続けています" in job["message"]
    value = monitor(daq)
    assert value["summary"] == "RUNNING" and value["auto_run_enabled"] is False
    assert "STOP" not in published(daq)


def test_start_refuses_processes_in_different_states(daq, fake):
    fake("Sampler=2")
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 2}})
    assert operate(daq, "change_state", command="CONNECT", services=["Sampler"],
                   instances=["Sampler:Sampler-0"])[0] == 200
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 1, "DEVICE READY": 1}})
    assert operate(daq, "start_run")[0] == 200
    job = finished(daq, "start_run")
    assert job["status"] == "failed" and "状態がそろっていません" in job["message"]
    assert "DEVICE READY: Sampler-0" in job["message"] and published(daq) == ["CONNECT"]


def test_missing_ip_only_matters_to_connected_services(linked, fake, redis_url):
    fake("Sampler=1", "Builder=1", "Other=1", anonymous=True)
    wait_for(lambda: len(counts(linked)) == 3)
    redis_cli(redis_url, "hdel", "daq_service:Other:Other-0:health", "hostIp")
    assert operate(linked, "start_run", services=["Sampler", "Builder"])[0] == 200
    assert finished(linked, "start_run")["status"] == "succeeded"
    assert operate(linked, "stop_run", services=["Sampler", "Builder"])[0] == 200
    assert finished(linked, "stop_run")["status"] == "succeeded"
    redis_cli(redis_url, "hdel", "daq_service:Sampler:Sampler-0:health", "hostIp")
    assert operate(linked, "start_run", services=["Builder"])[0] == 200
    assert "Sampler:Sampler-0" in finished(linked, "start_run")["message"]  # Builder connects to it


def test_unlinked_bind_channel_does_not_block_the_next_run(linked, fake, redis_url):
    assert operate(linked, "set_endpoint", service="Builder", channel="monitor",
                   options={"type": "pub", "method": "bind"})[0] == 200
    fake("Sampler=1", "Builder=1")
    wait_for(lambda: len(counts(linked)) == 2)
    for _ in range(2):
        assert operate(linked, "start_run")[0] == 200
        assert finished(linked, "start_run")["status"] == "succeeded"
        assert operate(linked, "stop_run")[0] == 200
        assert finished(linked, "stop_run")["status"] == "succeeded"
        assert redis_cli(redis_url, "hget", "daq_service:Builder:Builder-0:channel:monitor", "bound") == "1"


HEALTH = "daq_service:Sampler:Sampler-0:health"


def restored(node):
    return [entry["detail"] for entry in http("GET", node.url + "/api/operation-log?limit=200")[1]
            if entry["operation"] == "restore_ip"]


def test_auto_run_survives_an_outage_that_expired_the_address(linked, fake, redis_url):
    fake("Sampler=2", "Builder=1", ttl=2)
    wait_for(lambda: counts(linked) == {"Sampler": {"IDLE": 2}, "Builder": {"IDLE": 1}})
    assert operate(linked, "start_run", run_number=5)[0] == 200
    assert finished(linked, "start_run")["status"] == "succeeded"
    sent = published(linked)

    redis_cli(redis_url, "sadd", "fake:offline", "Sampler-0")
    wait_for(lambda: counts(linked) == {"Sampler": {"RUNNING": 1}, "Builder": {"RUNNING": 1}})
    # The change falls due while Sampler-0 is cut off: it waits instead of going on without it.
    assert operate(linked, "configure", auto_run_enabled=True, auto_run_seconds=60)[0] == 200
    redis_cli(redis_url, "set", "run_info:run_start_unix_time", str(int(time.time()) - 120))
    wait_for(lambda: any("Sampler:Sampler-0" in event["detail"] and "待ちます" in event["detail"]
                         for event in monitor(linked)["events"]))
    time.sleep(2)
    assert published(linked) == sent and redis_cli(redis_url, "exists", HEALTH) == "0"

    redis_cli(redis_url, "srem", "fake:offline", "Sampler-0")
    job = finished(linked, "auto_run_change")
    assert job["status"] == "succeeded", job
    assert monitor(linked)["auto_run_enabled"] is True and monitor(linked)["latest_run_number"] == 6
    assert len(restored(linked)) == 1 and "Sampler:Sampler-0" in restored(linked)[0]
    health = redis_cli(redis_url, "hgetall", HEALTH).split()
    assert {"hostIp", "127.0.0.1", "uuid", "instanceID", "serviceName", "createdTime", "hostName"} <= set(health)
    assert 0 < int(redis_cli(redis_url, "ttl", HEALTH)) <= 2


def test_restores_an_address_that_was_put_back_by_hand_before(daq, fake, redis_url):
    assert operate(daq, "configure", restore_ip_seconds=1)[0] == 200
    process = fake("Sampler=1", ttl=2)
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 1}})
    process.terminate()
    process.wait(10)
    wait_for(lambda: counts(daq) == {})
    # A process METIS never saw complete: no startup fields except the address set by hand.
    presence = HEALTH.replace("health", "presence")

    def keep(uuid, *fields):
        redis_cli(redis_url, "del", HEALTH)
        redis_cli(redis_url, "hset", HEALTH, "uptime", "1", *fields)
        redis_cli(redis_url, "expire", HEALTH, "60")
        redis_cli(redis_url, "setex", presence, "60", uuid)
        redis_cli(redis_url, "setex", HEALTH.replace("health", "fair-mq-state"), "60", "RUNNING")
    keep("second")
    # Not the process that was remembered: the old address must not be given to it.
    wait_for(lambda: monitor(daq)["without_ip"] == ["Sampler:Sampler-0"])
    time.sleep(2)
    assert redis_cli(redis_url, "hexists", HEALTH, "hostIp") == "0" and restored(daq) == []

    redis_cli(redis_url, "hset", HEALTH, "hostIp", "10.0.0.2")
    wait_for(lambda: not monitor(daq)["without_ip"])
    time.sleep(1.5)
    keep("second")
    assert wait_for(lambda: redis_cli(redis_url, "hget", HEALTH, "hostIp")) == "10.0.0.2"
    wait_for(lambda: restored(daq))


def test_restore_refuses_dead_replaced_and_everlasting_keys(redis_url):
    """The script itself, for changes between METIS reading a process and writing to it."""
    import redis
    from devices.nestdaq.identity import RESTORE
    client = redis.Redis.from_url(redis_url + "/0", decode_responses=True)

    def attempt():
        return client.eval(RESTORE, 2, "h", "p", "mine", "uuid", "mine", "hostIp", "10.0.0.1")
    client.set("p", "mine")
    assert attempt() == 0 and not client.exists("h")  # expired: not created again
    client.hset("h", "uptime", "1")
    assert attempt() == 0  # would never expire
    client.expire("h", 60)
    client.set("p", "other")
    assert attempt() == 0  # replaced
    client.delete("p")
    assert attempt() == 0  # gone
    client.set("p", "mine")
    client.hset("h", "hostIp", "10.0.0.9")
    assert attempt() == 0 and client.hget("h", "hostIp") == "10.0.0.9"  # never overwritten
    client.hdel("h", "hostIp")
    assert attempt() == 1 and client.hget("h", "hostIp") == "10.0.0.1" and client.ttl("h") > 0


def test_restore_interval_is_a_setting_and_is_announced(daq, fake, redis_url):
    fake("Sampler=1")
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 1}})
    assert monitor(daq)["restore_ip_seconds"] == 5
    for wrong in (-1, 0.5, 301, "5", True):
        assert operate(daq, "configure", restore_ip_seconds=wrong)[0] == 400
    assert operate(daq, "configure", restore_ip_seconds=300)[0] == 200
    wait_for(lambda: counts(daq) == {"Sampler": {"IDLE": 1}})
    time.sleep(1.5)  # noted once; the next check is five minutes away
    redis_cli(redis_url, "hdel", HEALTH, "hostIp")
    wait_for(lambda: monitor(daq)["restoring_ip"] == ["Sampler:Sampler-0"])
    assert monitor(daq)["without_ip"] == ["Sampler:Sampler-0"] and restored(daq) == []
    # A start does not wait for the interval.
    assert operate(daq, "start_run", run_number=1)[0] == 200
    assert finished(daq, "start_run")["status"] == "succeeded" and len(restored(daq)) == 1

    assert operate(daq, "configure", restore_ip_seconds=0)[0] == 200
    redis_cli(redis_url, "hdel", HEALTH, "hostIp")
    wait_for(lambda: monitor(daq)["without_ip"] == ["Sampler:Sampler-0"])
    time.sleep(2)
    assert monitor(daq)["restoring_ip"] == [] and len(restored(daq)) == 1
    assert redis_cli(redis_url, "hexists", HEALTH, "hostIp") == "0"


def rates(**values):
    """Metrics as model.read_metrics gives them: rates(S={"mb_out": 1}) for one process each."""
    return {name: {"channels": {"c[0]": channel}} for name, channel in values.items()}


def test_dataflow_tells_where_the_data_stops():
    from devices.nestdaq.dataflow import DataFlow
    instances = {("AmQStrTdcSampler", "A"): {"state": "RUNNING"}, ("AmQStrTdcSampler", "B"): {"state": "RUNNING"},
                 ("Builder", "X"): {"state": "RUNNING"}, ("Frames", "T"): {"state": "RUNNING"},
                 ("Filter", "F"): {"state": "RUNNING"}, ("Sink", "Z"): {"state": "RUNNING"},
                 ("Plain", "P"): {"state": "RUNNING"}, ("Idle", "I"): {"state": "READY"}}
    flow = DataFlow()

    def kinds(now, metrics):
        flow.update(instances, metrics, now, now)
        return {name: entry["kind"] for (_, name), entry in flow.lasting(10, now).items()}
    good = rates(A={"mb_out": 1.0, "msg_out": 100}, B={"mb_out": 1.0, "msg_out": 100}, X={"mb_in": 1.0, "mb_out": 1.0},
                 T={"mb_in": 2.0, "mb_out": 2.0}, F={"mb_in": 2.0, "mb_out": 0.0}, Z={"mb_in": 2.0}, I={"mb_out": 0.0})
    # F has never let anything pass, P has no metrics, I is not running: nothing to report.
    assert kinds(0, good) == kinds(20, good) == {}
    bad = {**good, **rates(A={"mb_out": 0.0, "msg_out": 0.0}, B={"mb_out": 0.0, "msg_out": 1.0},
                           X={"mb_in": 0.0, "mb_out": 0.0}, T={"mb_in": 1.0, "mb_out": 0.0}, Z={"mb_in": 0.0})}
    assert kinds(30, bad) == kinds(39, bad) == {}
    assert kinds(40, bad) == {"A": "silent", "B": "silent", "T": "blocked", "X": "starved", "Z": "starved"}
    assert list(kinds(41, bad)) == ["A", "B", "T", "X", "Z"]  # the origin first
    assert not flow.stopped[("AmQStrTdcSampler", "A")]["empty"] and flow.stopped[("AmQStrTdcSampler", "B")]["empty"]
    assert kinds(42, good) == {} and kinds(43, bad) == {}  # a short return starts the count again
    assert kinds(60, bad) and kinds(61, {}) == {}  # metrics cannot be read: nothing is known

    def told():
        flow.update(instances, bad, 70, 70)
        for entry in flow.stopped.values():
            entry["told"] = True
    told()
    assert flow.update(instances, {**bad, "A": {"cpu": 3.0, "channels": {}}}, 71, 71) == {}  # its rates are missing
    told()
    assert ("AmQStrTdcSampler", "A") in flow.update(instances, good, 72, 72)
    told()
    stopped = {name: {"state": "READY"} for name in instances}
    assert flow.update(stopped, good, 73, 73) == {}  # not running: the last rates mean nothing


def test_running_without_data_is_reported_until_it_returns(daq, fake, redis_url):
    fake("AmQStrTdcSampler=2", "Sink=1")
    wait_for(lambda: len(counts(daq)) == 2)
    for wrong in (-1, 2, 3601, "10", True):
        assert operate(daq, "configure", no_data_seconds=wrong)[0] == 400
    assert monitor(daq)["no_data_seconds"] == 10
    assert operate(daq, "configure", no_data_seconds=3)[0] == 200
    wait_for(lambda: len(counts(daq)) == 2)
    # Like a sampler that could not connect at the start of the run, and one whose board is silent.
    redis_cli(redis_url, "sadd", "fake:silent", "AmQStrTdcSampler-0")
    redis_cli(redis_url, "sadd", "fake:empty", "AmQStrTdcSampler-1")
    assert operate(daq, "start_run", run_number=7)[0] == 200
    assert finished(daq, "start_run")["status"] == "succeeded"
    assert monitor(daq)["no_data"] == []
    found = wait_for(lambda: len(monitor(daq)["no_data"]) == 2 and monitor(daq)["no_data"], timeout=15)
    assert [item["instance"] for item in found] == ["AmQStrTdcSampler-0", "AmQStrTdcSampler-1"]
    assert "つながっていないか" in found[0]["text"] and "ボードがデータを出していない" in found[1]["text"]
    wait_for(lambda: daq.devices()["N:daq"]["state"] == "critical")
    assert monitor(daq)["summary"] == "RUNNING" and "STOP" not in published(daq)

    redis_cli(redis_url, "del", "fake:silent", "fake:empty")
    wait_for(lambda: monitor(daq)["no_data"] == [] and daq.devices()["N:daq"]["state"] == "healthy")

    def notes():
        return [(entry["outcome"], entry["detail"]) for entry in http(
            "GET", daq.url + "/api/operation-log?limit=200")[1] if entry["operation"] == "no_data"]
    wait_for(lambda: any(outcome == "ok" for outcome, _ in notes()))
    assert sum(outcome == "failed" and "ラン 7" in detail for outcome, detail in notes()) in (1, 2)

    # Stopping takes the data away too: that is no fault, and no return either.
    before = notes()
    assert operate(daq, "stop_run")[0] == 200
    assert finished(daq, "stop_run")["status"] == "succeeded"
    time.sleep(4)
    assert monitor(daq)["no_data"] == [] and notes() == before
