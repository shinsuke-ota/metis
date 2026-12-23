"""Process plugin: start, stop, crash detection and adoption across a node restart."""
import json
import os
import time
import urllib.request

import pytest

from tests.test_tree import NodeProcess, http, wait_for


def monitor(node):
    with urllib.request.urlopen(node.url + "/api/devices/H:proc/monitors/processes/events", timeout=10) as stream:
        for line in stream:
            if line.startswith(b"data: "):
                return {item["name"]: item for item in json.loads(line[6:])["processes"]}
    raise AssertionError("no monitor value")


def operate(node, operation, **parameters):
    return http("POST", node.url + "/api/devices/H:proc/operations",
                {"operation": operation, "parameters": parameters})


@pytest.fixture
def programs(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    worker = bin_dir / "worker.sh"
    worker.write_text("#!/bin/sh\necho started \"$@\"\nexec sleep 300\n")
    worker.chmod(0o755)
    crash = bin_dir / "crash.sh"
    crash.write_text("#!/bin/sh\necho bye\nsleep 1\nexit 3\n")
    crash.chmod(0o755)
    launcher = bin_dir / "launcher.sh"
    launcher.write_text("#!/bin/sh\nsh -c 'trap \"\" TERM; while :; do sleep 0.1; done' &\necho $! > child.pid\nwait\n")
    launcher.chmod(0o755)
    outside = tmp_path / "outside.sh"
    outside.write_text("#!/bin/sh\nexit 0\n")
    outside.chmod(0o755)
    monkeypatch.delenv("METIS_PROCESS_ALLOWED_DIRS", raising=False)
    return {"bin": str(bin_dir), "worker": str(worker), "crash": str(crash), "outside": str(outside), "launcher": str(launcher)}


def start_node(tmp_path, programs):
    node = NodeProcess(tmp_path, "H")
    status, body = http("PUT", node.url + "/api/config", {"node_id": "H", "allowed_program_dirs": ["relative"]})
    assert status == 422 and "絶対パス" in body["detail"]
    node.configure(node_id="H", device_plugin="process", device_instances=["proc"])
    status, body = operate(node, "configure", processes=[{"name": "x", "command": [programs["worker"]]}])
    assert status == 400 and "ディレクトリ" in body["detail"]  # nothing allowed yet
    node.configure(node_id="H", device_plugin="process", device_instances=["proc"],
                   allowed_program_dirs=[programs["bin"]])
    return node


def test_start_stop_crash_and_adoption(tmp_path, programs):
    node = start_node(tmp_path, programs)
    try:
        status, body = operate(node, "configure", processes=[{"name": "x", "command": [programs["outside"]]}])
        assert status == 400 and "許可されたディレクトリ" in body["detail"]
        status, body = operate(node, "configure", processes=[
            {"name": "Sampler-0", "command": [programs["worker"], "Sampler"]},
            {"name": "bad", "command": [programs["crash"]]}])
        assert status == 200, body

        status, body = operate(node, "start", name="Sampler-0")
        assert status == 200
        pid = body["pid"]
        assert wait_for(lambda: monitor(node)["Sampler-0"]["running"])
        assert wait_for(lambda: "started Sampler" in operate(node, "tail", name="Sampler-0")[1]["text"])
        assert operate(node, "start", name="Sampler-0")[0] == 400

        # A program that exits on its own turns the device critical.
        assert operate(node, "start", name="bad")[0] == 200
        crashed = wait_for(lambda: monitor(node)["bad"] if monitor(node)["bad"]["unexpected_exit"] else None)
        assert crashed["exit_code"] == 3
        assert wait_for(lambda: node.devices()["H:proc"]["state"] == "critical")
    finally:
        node.stop()

    # The program survives the node and is adopted by the restarted one.
    os.kill(pid, 0)
    node = NodeProcess(tmp_path, "H")
    try:
        item = wait_for(lambda: monitor(node)["Sampler-0"])
        assert item["running"] and item["adopted"] and item["pid"] == pid
        assert operate(node, "stop", name="Sampler-0")[1]["status"] == "stopping"
        item = wait_for(lambda: monitor(node)["Sampler-0"] if not monitor(node)["Sampler-0"]["running"] else None)
        assert not item["unexpected_exit"]
        with pytest.raises(ProcessLookupError):
            wait_for(lambda: os.kill(pid, 0))
        log = http("GET", node.url + "/api/operation-log")[1]
        assert [entry["operation"] for entry in log if entry["kind"] == "action"][:1] == ["stop"]
    finally:
        node.stop()


def test_stop_waits_for_the_whole_process_group(tmp_path, programs):
    node = start_node(tmp_path, programs)
    try:
        assert operate(node, "configure", processes=[
            {"name": "launch", "command": [programs["launcher"]], "cwd": str(tmp_path),
             "env": {"NESTDAQ_TEST": "1"}}])[0] == 200
        assert monitor(node)["launch"]["env"] == {"NESTDAQ_TEST": "1"}
        assert operate(node, "start", name="launch")[0] == 200
        child = int(wait_for(lambda: (tmp_path / "child.pid").exists() and (tmp_path / "child.pid").read_text().strip()))
        assert operate(node, "stop", name="launch")[0] == 200
        # The child ignores SIGTERM, so the launcher's exit alone must not end the stop.
        time.sleep(3)
        assert monitor(node)["launch"]["stopping"]
        item = wait_for(lambda: monitor(node)["launch"] if not monitor(node)["launch"]["stopping"] else None, timeout=20)
        assert not item["running"]
        with pytest.raises(ProcessLookupError):
            wait_for(lambda: os.kill(child, 0))
        log = http("GET", node.url + "/api/operation-log")[1]
        assert any(entry["outcome"] == "forced" for entry in log)
    finally:
        node.stop()
