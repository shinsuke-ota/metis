"""Read and write the NestDAQ key space in Redis.

NestDAQ (https://github.com/spadi-alliance/nestdaq) keeps its control state in
Redis. The names below follow plugins/Constants.h, plugins/MetricsPlugin.h,
plugins/TopologyConfig.cxx and controller/WebGui.cxx of that repository:

* ``daq_service:<service>:<instance>:fair-mq-state`` FairMQ state of each process
* ``daq_service:<service>:<instance>:updatedTime``   last heartbeat (text date)
* ``daq_service:<service>:<instance>:health``        hash with hostName, hostIp, uptime
* ``run_info:run_number`` / ``run_info:latest_run_number``
* ``daqctl`` pub/sub channel carrying ``change_state`` commands
* ``daq_service:topology:endpoint:<service>:<channel>`` hash of socket options
* ``daq_service:topology:link:<service1>:<channel1>,<service2>:<channel2>``
* metrics database: hashes ``metrics:cpu-stat``, ``metrics:ram-stat`` (field = instance)
  and ``metrics:num-msg``, ``metrics:mb`` (field = ``<instance>:<channel>[i].in|out``)
"""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TOP = "daq_service"

# fair::mq::State in the order of its enum (the ``state-id`` NestDAQ reports).
STATES = (
    "UNDEFINED", "OK", "ERROR", "IDLE", "INITIALIZING DEVICE", "INITIALIZED", "BINDING",
    "BOUND", "CONNECTING", "DEVICE READY", "INITIALIZING TASK", "READY", "RUNNING",
    "RESETTING TASK", "RESETTING DEVICE", "EXITING",
)

# Commands DaqServicePlugin accepts in change_state (Constants.h).
COMMANDS = (
    "CONNECT", "INIT TASK", "RUN", "STOP", "RESET TASK", "RESET DEVICE", "END",
)

# Endpoint fields documented in nestdaq/scripts/README.md.
ENDPOINT_FIELDS = (
    "type", "method", "address", "transport", "sndBufSize", "rcvBufSize", "sndKernelSize",
    "linger", "rateLogging", "portRangeMin", "portRangeMax", "autoBind", "numSockets",
    "autoSubChannel", "waitForPeerConnection",
)
SOCKET_TYPES = ("push", "pull", "pub", "sub", "req", "rep", "dealer", "router", "pair")
SENDING_TYPES = ("push", "pub")
NAME = re.compile(r"[A-Za-z0-9_.\-]{1,100}")


def join(*parts, sep=":"):
    return sep.join(parts)


def normalise_url(url):
    """NestDAQ writes tcp://host:port/db; redis-py wants redis://."""
    url = url.strip()
    if url.startswith("tcp://"):
        url = "redis://" + url[len("tcp://"):]
    return url


PARAMETER_DB = 2  # NestDAQ's default parameter-config-uri DB


def with_db(url, db):
    """The same Redis server as url, database db."""
    parts = urlsplit(normalise_url(url))
    query = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True) if key != "db"]
    if parts.scheme == "unix":  # the path is the socket: the database goes in the query
        return f"unix://{parts.netloc}{parts.path}?{urlencode(query + [('db', str(db))])}"
    # redis-py lets ?db= override the path, so drop it and select the database by path.
    return urlunsplit((parts.scheme, parts.netloc, f"/{db}", urlencode(query), ""))


def check_name(value, what):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError(f"{what} は英数字・_・-・. の 1〜100 文字で指定してください")
    return value


async def scan(client, pattern):
    return sorted([key async for key in client.scan_iter(match=pattern, count=1000)])


async def read_instances(client, sep=":"):
    """Return {(service, instance): {state, updated, host, ip, uptime_ms}}."""
    keys = await scan(client, join(TOP, "*", "*", "fair-mq-state", sep=sep))
    found = []
    for key in keys:
        parts = key.split(sep)
        if len(parts) == 4 and parts[0] == TOP:
            found.append((parts[1], parts[2]))
    if not found:
        return {}
    pipe = client.pipeline(transaction=False)
    for service, instance in found:
        base = join(TOP, service, instance, sep=sep)
        pipe.get(join(base, "fair-mq-state", sep=sep))
        pipe.get(join(base, "updatedTime", sep=sep))
        pipe.hmget(join(base, "health", sep=sep), "hostName", "hostIp", "uptime")
    values = await pipe.execute()
    result = {}
    for index, (service, instance) in enumerate(found):
        state, updated, (host, ip, uptime) = values[3 * index: 3 * index + 3]
        if state is None:  # expired between SCAN and GET
            continue
        result[(service, instance)] = {
            "state": state, "updated": updated, "host": host, "ip": ip,
            "uptime_ms": int(uptime) if uptime and uptime.isdigit() else None,
        }
    return result


# Keys of the earlier metis_vue/metis_fastapi NestDAQ controller, kept so both can share a Redis.
HOOK_KEYS = {"pre_start": "run_info:pre_start_script", "post_start": "run_info:post_start_script",
             "pre_stop": "run_info:pre_stop_script", "post_stop": "run_info:post_stop_script"}
RUN_INFO_TEXT = ("run_comment", "daq_error_status", "run_start_unix_time")


async def read_run_info(client):
    keys = ["run_info:run_number", "run_info:latest_run_number",
            *(f"run_info:{name}" for name in RUN_INFO_TEXT), *HOOK_KEYS.values()]
    values = await client.mget(*keys)
    info = {"run_number": to_int(values[0]), "latest_run_number": to_int(values[1])}
    info.update({name: value or "" for name, value in zip(RUN_INFO_TEXT, values[2:5])})
    info["hooks"] = {name: (value or "").strip() for name, value in zip(HOOK_KEYS, values[5:])}
    return info


def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


async def read_metrics(client, sep=":"):
    """Return {instance: {cpu, ram, msg_in, msg_out, mb_in, mb_out, channels}}."""
    pipe = client.pipeline(transaction=False)
    for name in ("cpu-stat", "ram-stat", "num-msg", "mb"):
        pipe.hgetall(join("metrics", name, sep=sep))
    cpu, ram, messages, megabytes = await pipe.execute()
    result = {}

    def entry(instance):
        return result.setdefault(instance, {"cpu": None, "ram": None, "msg_in": 0.0, "msg_out": 0.0,
                                            "mb_in": 0.0, "mb_out": 0.0, "channels": {}})
    for instance, value in cpu.items():
        entry(instance)["cpu"] = to_float(value)
    for instance, value in ram.items():
        entry(instance)["ram"] = to_float(value)
    for field, quantity in ((messages, "msg"), (megabytes, "mb")):
        for name, value in field.items():
            channel_id, _, direction = name.rpartition(".")
            instance, _, channel = channel_id.partition(sep)
            number = to_float(value)
            if direction not in ("in", "out") or not channel or number is None:
                continue
            item = entry(instance)
            item[f"{quantity}_{direction}"] += number
            item["channels"].setdefault(channel, {})[f"{quantity}_{direction}"] = number
    return result


async def read_topology(client, sep=":"):
    prefix = join(TOP, "topology", sep=sep)
    endpoint_keys = await scan(client, join(prefix, "endpoint", "*", sep=sep))
    link_keys = await scan(client, join(prefix, "link", "*", sep=sep))
    pipe = client.pipeline(transaction=False)
    for key in endpoint_keys:
        pipe.hgetall(key)
    fields = await pipe.execute() if endpoint_keys else []
    endpoints = []
    for key, values in zip(endpoint_keys, fields):
        rest = key[len(join(prefix, "endpoint", "", sep=sep)):]
        service, _, channel = rest.partition(sep)
        if service and channel:
            endpoints.append({"service": service, "channel": channel, "options": values})
    links = []
    for key in link_keys:
        rest = key[len(join(prefix, "link", "", sep=sep)):]
        first, _, second = rest.partition(",")
        a_service, _, a_channel = first.partition(sep)
        b_service, _, b_channel = second.partition(sep)
        if a_service and a_channel and b_service and b_channel:
            links.append({"from_service": a_service, "from_channel": a_channel,
                          "to_service": b_service, "to_channel": b_channel})
    return {"endpoints": endpoints, "links": links}


# Device parameters (nestdaq plugins/ParameterConfigPlugin): every FairMQ process reads the hash
# parameters:<Service> (shared by Service-0, Service-1, …) and then parameters:<instance id>, plus any
# parameters:<id>:<sub> keys, into its properties. It re-reads them on a Redis keyspace notification of
# its two hashes, which needs notify-keyspace-events (daq-webctl sets "AKE"). Most devices only look at
# their properties in InitTask, so a change is used from the next INIT TASK.
PARAMETERS = "parameters"
FIELD = re.compile(r"[^\s]{1,200}")
MAX_PARAMETER_KEYS = 500


async def read_parameters(client, sep=":"):
    """[{name, key, type, fields}] for every parameters:* key; non-hash keys are listed read-only."""
    keys = (await scan(client, join(PARAMETERS, "*", sep=sep)))[:MAX_PARAMETER_KEYS]
    pipe = client.pipeline(transaction=False)
    for key in keys:
        pipe.type(key)
    types = await pipe.execute() if keys else []
    pipe = client.pipeline(transaction=False)
    for key, kind in zip(keys, types):
        if kind == "hash":
            pipe.hgetall(key)
        elif kind == "string":
            pipe.get(key)
        else:
            pipe.echo("")
    values = await pipe.execute() if keys else []
    result = []
    for key, kind, value in zip(keys, types, values):
        name = key[len(join(PARAMETERS, "", sep=sep)):]
        result.append({"name": name, "key": key, "type": kind,
                       "fields": dict(sorted(value.items())) if kind == "hash" else {},
                       "value": value if kind == "string" else None})
    return result


async def keyspace_notifications(client):
    """True/False whether hash changes reach the processes, or None if CONFIG GET is not allowed."""
    try:
        config = await client.config_get("notify-keyspace-events")
    except Exception:  # CONFIG may be renamed or disabled on a shared server
        return None
    flags = next(iter(config.values()), "") if config else ""
    return "K" in flags and ("A" in flags or "h" in flags)


def parameter_key(name, sep=":"):
    check_name(name, "パラメータの対象（サービス名かインスタンス ID）")
    return join(PARAMETERS, name, sep=sep)


def check_field(field):
    if not isinstance(field, str) or not FIELD.fullmatch(field):
        raise ValueError("フィールド名は空白を含まない 1〜200 文字で指定してください")
    return field


def endpoint_key(service, channel, sep=":"):
    return join(TOP, "topology", "endpoint", check_name(service, "サービス名"),
                check_name(channel, "チャネル名"), sep=sep)


def link_key(link, sep=":"):
    names = [check_name(link.get(field), label) for field, label in (
        ("from_service", "接続元サービス"), ("from_channel", "接続元チャネル"),
        ("to_service", "接続先サービス"), ("to_channel", "接続先チャネル"))]
    return join(TOP, "topology", "link",
                join(names[0], names[1], sep=sep) + "," + join(names[2], names[3], sep=sep), sep=sep)


def endpoint_options(options):
    if not isinstance(options, dict):
        raise ValueError("options はオブジェクトで指定してください")
    clean = {}
    for name, value in options.items():
        if name not in ENDPOINT_FIELDS:
            raise ValueError(f"未知のエンドポイント項目: {name}")
        if isinstance(value, bool):
            value = "true" if value else "false"
        if isinstance(value, (int, float)):
            value = str(value)
        if not isinstance(value, str) or len(value) > 200:
            raise ValueError(f"{name} の値は 200 文字以内の文字列で指定してください")
        value = value.strip()
        if value:
            clean[name] = value
    if clean.get("type") not in SOCKET_TYPES:
        raise ValueError("type は " + "/".join(SOCKET_TYPES) + " のいずれかです")
    if clean.get("method") not in ("bind", "connect"):
        raise ValueError("method は bind か connect です")
    return clean


def change_state_message(command, services=("all",), instances=("all",)):
    return json.dumps({"command": "change_state", "value": command,
                       "services": list(services), "instances": list(instances)})


def selected(instances, services, sep=":"):
    """Instances addressed by a change_state with these services (instances = all)."""
    if "all" in services:
        return dict(instances)
    return {key: value for key, value in instances.items() if key[0] in services}


def summarise(instances):
    """Overall state: the common state of all instances, MIXED, or NONE."""
    states = {item["state"] for item in instances.values()}
    if not states:
        return "NONE"
    return states.pop() if len(states) == 1 else "MIXED"
