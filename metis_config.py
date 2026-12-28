#!/usr/bin/env python3
"""多数の機器を YAML（または JSON）の設定ファイルでまとめて設定する。

    python metis_config.py items [機種]          設定ファイルに書ける項目を表示する
    python metis_config.py register 設定.yaml    機器を担当ノードに登録する
    python metis_config.py check 設定.yaml       機器の値を読み、設定ファイルと違うところを表示する
    python metis_config.py apply 設定.yaml       違うところだけを機器に書く

書き方は README の「一括設定」を参照。ファイル名を - にすると標準入力から読むので、
同じ形の JSON を出力するスクリプトともつなげられる。

終了コードは、設定ファイルどおりなら 0、違いや失敗が残れば 1、設定ファイルの誤りは 2。
"""
import argparse
import getpass
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatchcase
from pathlib import Path

import jsonschema
import yaml

# ノードへは HTTP プロキシを通さず直接つなぐ
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
OPERATION_TIMEOUT = 30
INITIALIZE_TIMEOUT = 180
WORKERS = 16  # 同時に扱う機器の数
Validator = jsonschema.Draft202012Validator
MISSING = object()  # 機器から読めなかった値


class ConfigError(Exception):
    """設定ファイルの誤り。機器には何も書いていない。"""


class DeviceError(Exception):
    """ノードや機器との通信、または操作の失敗。"""


# ----- 設定ファイル -----

class Loader(yaml.SafeLoader):
    """同じ項目を2回書いたら、黙って後のものを使わずに誤りとする YAML ローダー。"""

    def construct_mapping(self, node, deep=False):
        keys = [self.construct_object(key, deep=True) for key, _ in node.value if key.value != "<<"]
        for index, key in enumerate(keys):
            if key in keys[:index]:
                raise ConfigError(f"{node.start_mark.line + 1} 行目からの項目で {key} が重複しています")
        return super().construct_mapping(node, deep)


def numbers(text):
    """"001-003,7" -> ["001", "002", "003", "7"]。桁数は始まりの番号に合わせる。"""
    result = []
    for part in text.split(","):
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        first, last = (match[1], match[2] or match[1]) if match else ("1", "0")
        if int(first) > int(last):
            raise ConfigError(f"番号の範囲 {text} を読めません")
        result += [str(number).zfill(len(first)) for number in range(int(first), int(last) + 1)]
    return result


def expand_target(target):
    """"TDC:tdc[001-100]" -> [("TDC:tdc001", 1), ...]。範囲がなければ番号は None。"""
    parts = re.split(r"\[([^\]]*)\]", target)
    if len(parts) == 1:
        return [(target, None)]
    if len(parts) != 3:
        raise ConfigError(f"{target}: 範囲は1か所だけ書けます")
    return [(parts[0] + text + parts[2], int(text)) for text in numbers(parts[1])]


def expand_channels(name):
    """"1234567/0-15" -> ["1234567/0", ...]、"1-4" -> ["1", ...]"""
    head, slash, tail = str(name).rpartition("/")
    return [head + slash + text for text in numbers(tail)]


def substitute(value, number):
    """文字列中の {n} を機器の番号に、${NAME} を環境変数に置き換える。"""
    if isinstance(value, dict):
        return {key: substitute(item, number) for key, item in value.items()}
    if isinstance(value, list):
        return [substitute(item, number) for item in value]
    if not isinstance(value, str):
        return value

    def variable(match):
        if match[1] is None:
            if number is None:
                raise ConfigError("{n} は target に範囲を書いたときだけ使えます")
            return str(number)
        if match[1] not in os.environ:
            raise ConfigError(f"環境変数 {match[1]} がありません")
        return os.environ[match[1]]
    return re.sub(r"\$\{(\w+)\}|\{n\}", variable, value)


def load(text):
    """設定ファイルを読み、(ノード, 機器) を返す。同じ項目は後に書いたものが優先。

    ノード: {node_id: {"url", "set"}}、機器: {device_id: {"plugin", "device", "channels"}}
    """
    try:
        entries = yaml.load(text, Loader)
    except yaml.YAMLError as error:
        raise ConfigError(f"YAML / JSON として読めません: {error}") from None
    if not isinstance(entries, list):
        raise ConfigError("target を持つ項目の一覧（- target: ...）で書いてください")
    nodes, devices = {}, {}
    for position, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or not isinstance(entry.get("target"), str):
            raise ConfigError(f"{position} 番目の項目に target がありません")
        target = entry["target"]
        is_device = ":" in target
        allowed = {"target", "set"} | ({"plugin", "channels"} if is_device else {"url"})
        if entry.keys() - allowed:
            raise ConfigError(f"{target}: ここに {', '.join(map(str, entry.keys() - allowed))} は書けません")
        for key in ("set", "channels"):
            if not isinstance(entry.get(key) or {}, dict):
                raise ConfigError(f"{target}: {key} は「項目: 値」の形で書いてください")
        try:
            for name, number in expand_target(target):
                values = substitute(entry.get("set") or {}, number)
                if not is_device:
                    node = nodes.setdefault(name, {"url": "", "set": {}})
                    node["url"] = substitute(entry.get("url", node["url"]), number)
                    node["set"].update(values)
                    continue
                device = devices.setdefault(name, {"plugin": "", "device": {}, "channels": {}})
                device["plugin"] = entry.get("plugin", device["plugin"])
                device["device"].update(values)
                for channels, items in (entry.get("channels") or {}).items():
                    if not isinstance(items, dict):
                        raise ConfigError(f"チャンネル {channels} は「項目: 値」の形で書いてください")
                    for channel in expand_channels(channels):
                        device["channels"].setdefault(channel, {}).update(substitute(items, number))
        except ConfigError as error:
            raise ConfigError(f"{target}: {error}") from None
    return nodes, devices


# ----- METIS の API -----

def call(method, url, body=None, timeout=10):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"}, method=method)
    try:
        with OPENER.open(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        text = error.read().decode(errors="replace")
        try:
            text = json.loads(text)["detail"]
        except (ValueError, KeyError, TypeError):
            pass
        raise DeviceError(f"{text}（HTTP {error.code}）") from None
    except (OSError, ValueError) as error:
        raise DeviceError(f"{url} に接続できません: {error}") from None


class Device:
    """1台の機器の、書きたい値と METIS 経由の読み書き。"""

    def __init__(self, base, device_id, wanted):
        self.id, self.wanted = device_id, wanted
        self.url = f"{base}/api/devices/{device_id}/operations"
        self.operations = {}
        self.items, self.channel_items = {}, {}

    def operate(self, operation, parameters=None):
        return call("POST", self.url, {"operation": operation, "parameters": parameters or {},
                                       "timeout": OPERATION_TIMEOUT, "operator": operator_name()},
                    OPERATION_TIMEOUT + 5)

    def prepare(self):
        """プラグインの宣言を読み、設定ファイルの項目名と値を確かめる。誤りの一覧を返す。"""
        self.operations = call("GET", self.url)["operations"] or {}
        if "write_config" not in self.operations or "read_config" not in self.operations:
            raise DeviceError("この機器のプラグインは一括設定に対応していません")
        schema = self.operations["write_config"]["parameters"]["properties"]
        channels = schema.get("channels", {})
        self.items = schema.get("device", {}).get("properties", {})
        self.channel_items = channels.get("additionalProperties", {}).get("properties", {})
        errors = check_values(self.wanted["device"], self.items)
        for channel, values in self.wanted["channels"].items():
            pattern = channels.get("propertyNames", {}).get("pattern")
            if not channels or pattern and not re.search(pattern, channel):
                errors.append(f"チャンネル {channel} はありません")
            else:
                errors += [f"{channel} {text}" for text in check_values(values, self.channel_items)]
        return errors

    def read(self):
        return self.operate("read_config")

    def connection(self):
        return {name: value for name, value in self.wanted["device"].items() if self.items[name].get("x-connection")}

    def differences(self, state):
        """[(チャンネル, 項目, 今の値, 書きたい値)]。読み戻せない項目は含めない。

        接続先が違う間は、別の機器の値を比べないように、接続の項目だけを返す。
        """
        connection = compare("", self.connection(), state["device"], self.items)
        if connection:
            return connection
        result = compare("", self.wanted["device"], state["device"], self.items)
        for channel, values in self.wanted["channels"].items():
            result += compare(channel, values, state["channels"].get(channel, {}), self.channel_items)
        return result

    def declaration(self, channel, name):
        return (self.channel_items if channel else self.items)[name]

    def describe(self, difference):
        channel, name, now, wanted = difference
        note = "（照合のみ）" if self.declaration(channel, name).get("readOnly") else ""
        where = f"{channel} " if channel else ""
        return f"{where}{name}: {'不明' if now is MISSING else show(now)} → {show(wanted)}{note}"

    def problems(self, differences):
        """この機器のファームウェアなどの都合で書けない値を、書く前に調べる。"""
        device, channels = {}, {}
        for channel, name, _, wanted in self.writable(differences):
            (channels.setdefault(channel, {}) if channel else device)[name] = wanted
        for name, value in self.wanted["device"].items():
            if self.items[name].get("writeOnly") and not self.items[name].get("x-connection"):
                device[name] = value
        body = {key: values for key, values in (("device", device), ("channels", channels)) if values}
        return self.operate("write_config", {**body, "validate": True})["errors"] if body else []

    def writable(self, differences):
        return [item for item in differences if not self.declaration(item[0], item[1]).get("readOnly")]

    def apply(self, initialize):
        """違うところだけを書き、読み直して残った違いを返す。"""
        state = self.read()
        connection = self.connection()
        secret = any(self.items[name].get("writeOnly") for name in connection)
        if secret or compare("", connection, state["device"], self.items):
            self.operate("write_config", {"device": connection})
            state = self.read()
        if initialize:
            if state["error"]:
                raise DeviceError(state["error"])
            self.initialize()
            state = self.read()
        if state["error"]:
            raise DeviceError(state["error"])
        changes = {}
        for channel, name, _, wanted in self.writable(self.differences(state)):
            changes.setdefault(channel, {})[name] = wanted
        for name, value in self.wanted["device"].items():
            if self.items[name].get("writeOnly") and name not in connection:
                changes.setdefault("", {})[name] = value
        # チャンネルごとに分けて送るので、1つが失敗しても、書けた分は METIS に保存される
        for channel, values in changes.items():
            self.operate("write_config", {"channels": {channel: values}} if channel else {"device": values})
        if changes:
            state = self.read()
            if state["error"]:
                raise DeviceError(f"書いたあとに読み直せません: {state['error']}")
        return self.differences(state)

    def initialize(self):
        if "initialize" not in self.operations:
            raise DeviceError("この機器には初期化の操作がありません")
        job_id = self.operate("initialize")["id"]
        deadline = time.monotonic() + INITIALIZE_TIMEOUT
        while time.monotonic() < deadline:
            job = self.read().get("job") or {}
            if job.get("id") != job_id:
                raise DeviceError("初期化の結果がわかりません")
            if job["state"] == "succeeded":
                return
            if job["state"] == "failed":
                raise DeviceError(f"初期化に失敗しました: {job.get('error') or show(job.get('slots'))}")
            time.sleep(1)
        raise DeviceError("初期化が時間内に終わりませんでした")


def operator_name():
    try:
        return getpass.getuser()
    except (OSError, KeyError):
        return ""


def check_values(values, declared):
    """宣言にない項目と、型や範囲が合わない値を調べる。YAML が文字列と読む 1e-4 は数値に直す。"""
    errors = []
    for name, value in values.items():
        if name not in declared:
            errors.append(f"{name} という項目はありません（使える項目: {', '.join(declared)}）")
            continue
        types = declared[name].get("type")
        if isinstance(value, str) and "number" in (types if isinstance(types, list) else [types]):
            try:
                value = values[name] = float(value)
            except ValueError:
                pass
        for error in Validator(declared[name], format_checker=Validator.FORMAT_CHECKER).iter_errors(value):
            shown = "" if declared[name].get("writeOnly") else f" {show(value)}"
            errors.append(f"{name}:{shown} は使えません（{expected(error)}）")
    return errors


def expected(error):
    names = {"type": "型は", "minimum": "最小", "maximum": "最大", "enum": "使える値", "pattern": "書式",
             "maxLength": "最大文字数", "uniqueItems": "重複不可", "minItems": "最小個数", "format": "形式"}
    return f"{names.get(error.validator, error.validator)} {show(error.validator_value)}"


def compare(channel, wanted, current, declared):
    result = []
    for name, value in wanted.items():
        if declared[name].get("writeOnly"):
            continue
        now = current.get(name, MISSING)
        if not same(now, value, declared[name]):
            result.append((channel, name, now, value))
    return result


def same(now, wanted, declared):
    if isinstance(now, bool) != isinstance(wanted, bool):
        return False
    if isinstance(now, (int, float)) and isinstance(wanted, (int, float)):
        return math.isclose(now, wanted, rel_tol=1e-6)
    if declared.get("uniqueItems") and isinstance(now, list) and isinstance(wanted, list):
        return sorted(now) == sorted(wanted)
    return now == wanted


def show(value):
    return value if isinstance(value, str) and value else json.dumps(value, ensure_ascii=False)


# ----- コマンド -----

def each(devices, action):
    """機器ごとに並行して action を実行し、{機器: 結果か DeviceError} を設定ファイルの順で返す。"""
    def run(device):
        try:
            return action(device)
        except DeviceError as error:
            return error
        except (KeyError, TypeError, AttributeError) as error:
            return DeviceError(f"機器からの応答を読めません: {type(error).__name__}: {error}")
    with ThreadPoolExecutor(WORKERS) as pool:
        return dict(zip(devices, pool.map(run, devices)))


def confirm(question, yes):
    if yes:
        return True
    if not sys.stdin.isatty():
        print("確認できないので中止しました。確認なしで実行するには --yes を付けてください。")
        return False
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def find(base, wanted):
    """METIS にある機器を探し、設定ファイルの項目を確かめる。(使える機器, 失敗した機器の数) を返す。"""
    known = {info["id"]: info for info in call("GET", f"{base}/api/devices")}
    failed, found = {}, []
    for device_id, values in wanted.items():
        info = known.get(device_id)
        if info is None:
            failed[device_id] = "METIS に登録されていません（register で登録できます）"
        elif not info["connected"]:
            failed[device_id] = "担当ノードが切断されています"
        elif values["plugin"] and values["plugin"] != info["plugin"]["plugin_id"]:
            raise ConfigError(f"{device_id}: 設定ファイルでは {values['plugin']} ですが、"
                              f"METIS には {info['plugin']['plugin_id']} として登録されています")
        else:
            found.append(Device(base, device_id, values))
    usable, wrong = [], []
    for device, result in each(found, Device.prepare).items():
        if isinstance(result, DeviceError):
            failed[device.id] = result
        else:
            wrong += [f"{device.id}: {text}" for text in result]
            usable.append(device)
    if wrong:
        raise ConfigError("\n  ".join(["使えない項目や値があります。機器には何も書いていません。", *wrong]))
    for device_id, reason in failed.items():
        print(f"✗ {device_id}: {reason}")
    return usable, len(failed)


def survey(devices, *, applying=False):
    """今の値を読んで違いを表示する。(違いのある機器の数, 失敗した数, 書く項目の数) を返す。"""
    def look(device):
        state = device.read()
        differences = device.differences(state)
        connecting = any(device.declaration(item[0], item[1]).get("x-connection") for item in differences)
        problems = [] if connecting or state["error"] else device.problems(differences)
        return state, differences, connecting, problems

    different, failed, writes, wrong = 0, 0, 0, []
    for device, result in each(devices, look).items():
        if isinstance(result, DeviceError):
            print(f"✗ {device.id}: {result}")
            failed += 1
            continue
        state, differences, connecting, problems = result
        wrong += [f"{device.id}: {text}" for text in problems]
        writes += len(device.writable(differences))
        hidden = [name for name in device.wanted["device"] if device.items[name].get("writeOnly")]
        # 保存済みのパスワードが違うと読めないので、読めない機器でも書く項目として数える
        writes += len(hidden)
        for item in differences:
            print(f"≠ {device.id}  {device.describe(item)}")
        if connecting:
            print(f"  {device.id}  残りの項目は、接続先を設定してから照合します")
        elif state["error"]:
            print(f"✗ {device.id}: {state['error']}")
            failed += 1
            continue
        if hidden:
            print(f"? {device.id}  {', '.join(hidden)}: 読み戻せないので確認できません" + ("（毎回書きます）" if applying else ""))
        different += bool(differences)
    if wrong:
        raise ConfigError("\n  ".join(["この機器に書けない値があります。機器には何も書いていません。", *wrong]))
    return different, failed, writes


def check(args, nodes, devices):
    usable, failed = find(args.url, devices)
    different, unread, _ = survey(usable)
    failed += unread
    print(f"{len(devices)} 台: 一致 {len(devices) - different - failed}、違いあり {different}、失敗 {failed}")
    return 1 if different or failed else 0


def apply(args, nodes, devices):
    usable, failed = find(args.url, devices)
    different, unread, writes = survey(usable, applying=True)
    if not writes and not args.initialize:
        failed += unread
        print(f"{len(devices)} 台: 書くものはありません（違いあり {different}、失敗 {failed}）")
        return 1 if different or failed else 0
    question = f"{len(usable)} 台に設定を適用します（違い {writes} 項目）。"
    if args.initialize:
        question += "先に全台を初期化（リセット）します。"
    if not usable or not confirm(question + "よろしいですか？", args.yes):
        return 1
    remaining = 0
    for device, result in each(usable, lambda device: device.apply(args.initialize)).items():
        if isinstance(result, DeviceError):
            print(f"✗ {device.id}: {result}")
            failed += 1
            continue
        for item in result:
            print(f"≠ {device.id}  {device.describe(item)}")
        remaining += bool(result)
    print(f"{len(devices)} 台: 設定どおり {len(devices) - remaining - failed}、違いが残った {remaining}、失敗 {failed}")
    return 1 if remaining or failed else 0


def items(plugin):
    """プラグインの宣言から、設定ファイルに書ける項目を表示する。ノードにはつながない。"""
    declared = {}
    for path in sorted((Path(__file__).resolve().parent / "devices").glob("[a-z]*/manifest.json")):
        operation = json.loads(path.read_text(encoding="utf-8")).get("operations", {}).get("write_config")
        if operation:
            declared[path.parent.name] = operation["parameters"]["properties"]
    if plugin and plugin not in declared:
        raise ConfigError(f"{plugin} は一括設定に対応していません（対応: {', '.join(declared)}）")
    for position, name in enumerate([plugin] if plugin else declared):
        channels = declared[name].get("channels", {})
        print(("\n" if position else "") + f"■ {name}")
        for title, values in (("set", declared[name].get("device", {}).get("properties", {})),
                              ("channels", channels.get("additionalProperties", {}).get("properties", {}))):
            print_items(f"{title} に書く項目", {key: item for key, item in values.items() if not item.get("readOnly")})
            print_items(f"{title} の照合だけの項目（機器には書かない）",
                        {key: item for key, item in values.items() if item.get("readOnly")})
    return 0


def print_items(title, values):
    if not values:
        return
    print(f"\n  {title}")
    ranges = {name: value_range(schema) for name, schema in values.items()}
    first, second = max(map(width, values)), max(map(width, ranges.values()))
    for name, schema in values.items():
        note = "（読み戻せない）" if schema.get("writeOnly") else ""
        note = "（足し算で組み合わせる）" if "x-bits" in schema else note
        print(f"    {pad(name, first)}  {pad(ranges[name], second)}  {schema.get('description', '')}{note}")
        for value, meaning in (schema.get("x-bits") or schema.get("x-choices") or {}).items():
            print(" " * (first + second + 10) + f"{value} = {meaning}")


def width(text):
    """端末での表示幅。全角の文字は2桁と数える。"""
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)


def pad(text, columns):
    return text + " " * (columns - width(text))


def value_range(schema):
    """"0-7" のような、書ける値の短い説明。"""
    if "enum" in schema:
        return " / ".join(show(value) for value in schema["enum"])
    types = schema.get("type", "")
    if types == "array":
        return f"[{value_range(schema['items'])}, ...]"
    if "minimum" in schema and "maximum" in schema:
        return f"{schema['minimum']}-{schema['maximum']}"
    names = {"integer": "整数", "number": "数値", "string": "文字列", "boolean": "true / false"}
    return " / ".join(names.get(name, name) for name in (types if isinstance(types, list) else [types]))


FIXED = {"node_id", "device_plugin", "device_instances", "management_plugins"}


def registration(node_id, node, devices, current):
    """このノードに送る PUT /api/config の内容を作る。今ある登録は消さない。"""
    if current["node_id"] not in ("", node_id):
        raise ConfigError(f"{node_id}: {node['url']} は別のノード {current['node_id']} です")
    editable = {key for key in current if key not in FIXED and not key.startswith(("available_", "environment_"))
                and key != "management_publication_defaults"}
    if node["set"].keys() - editable:
        raise ConfigError(f"{node_id}: {', '.join(node['set'].keys() - editable)} は書けません"
                          f"（使える項目: {', '.join(sorted(editable))}）")
    # 数値の設定も API では文字列
    values = {key: str(value) if isinstance(current[key], str) else value for key, value in node["set"].items()}
    instances, managers = list(current["device_instances"]), dict(current["management_plugins"])
    plugin = current["device_plugin"]
    for device_id, device in devices.items():
        owner, _, instance = device_id.partition(":")
        if owner != node_id:
            continue
        name = device["plugin"]
        if not name:
            raise ConfigError(f"{device_id}: 登録するには plugin を書いてください")
        if name not in current["available_plugins"]:
            raise ConfigError(f"{device_id}: {node_id} に {name} というプラグインはありません")
        if name in current["available_management_plugins"]:
            managers[instance] = name
        elif instances and plugin != name:
            raise ConfigError(f"{device_id}: {node_id} には {plugin} が登録されています。"
                              "1つのノードに登録できる機器は1種類です")
        else:
            plugin = name
            if instance not in instances:
                instances.append(instance)
    return {"node_id": node_id, "parent_ws": current["parent_ws"], "device_plugin": plugin,
            "device_instances": instances, "management_plugins": managers, **values}


def register(args, nodes, devices):
    owners = dict.fromkeys(device_id.partition(":")[0] for device_id in devices)
    selected = [name for name in dict.fromkeys([*nodes, *owners]) if not args.only or name in owners]
    plans, failed = {}, 0
    for node_id in selected:
        node = nodes.get(node_id)
        if not node or not node["url"]:
            print(f"✗ {node_id}: ノードの url が書かれていないので登録できません")
            failed += 1
            continue
        url = node["url"].rstrip("/")
        try:
            current = call("GET", f"{url}/api/config")
        except DeviceError as error:
            print(f"✗ {node_id}: {error}")
            failed += 1
            continue
        body = registration(node_id, node, devices, current)
        changes = {key: value for key, value in body.items() if value != current[key]}
        for key, value in changes.items():
            if key == "device_instances":
                added = value[len(current[key]):]
                print(f"≠ {node_id}  機器を {len(added)} 台追加: {', '.join(added)}")
            else:
                print(f"≠ {node_id}  {key}: {show(current[key])} → {show(value)}")
        if changes:
            plans[url] = (node_id, body)
    if not plans:
        print("登録する変更はありません" if not failed else "登録できませんでした")
        return 1 if failed else 0
    if not confirm(f"{len(plans)} ノードの設定を変えます。よろしいですか？", args.yes):
        return 1
    for url, (node_id, body) in plans.items():
        try:
            call("PUT", f"{url}/api/config", body, OPERATION_TIMEOUT)
            print(f"{node_id}: 登録しました")
        except DeviceError as error:
            print(f"✗ {node_id}: {error}")
            failed += 1
    if failed:
        return 1
    # 子ノードが親につなぎ直して、機器が見えるまで待つ
    deadline = time.monotonic() + 20
    while True:
        try:
            visible = {info["id"] for info in call("GET", f"{args.url}/api/devices") if info["connected"]}
        except DeviceError as error:
            print(f"✗ {error}")
            return 1
        waiting = [device_id for device_id in devices if device_id not in visible]
        if not waiting:
            print(f"{len(devices)} 台が {args.url} から見えています")
            return 0
        if time.monotonic() > deadline:
            print(f"✗ {args.url} からまだ見えません: {', '.join(waiting)}（親ノードの設定 parent_ws を確かめてください）")
            return 1
        time.sleep(0.5)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["items", "register", "check", "apply"])
    parser.add_argument("file", nargs="?", help="設定ファイル（YAML か JSON）。- で標準入力。items では機種の名前（省略すると全機種）")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="機器が見えるノード（通常はルート）。既定は %(default)s")
    parser.add_argument("--only", metavar="PATTERN", help="対象の機器を絞る。例: 'TDC:*'")
    parser.add_argument("--yes", action="store_true", help="確認せずに実行する")
    parser.add_argument("--initialize", action="store_true", help="apply の前に機器を初期化（リセット）する")
    args = parser.parse_args(argv)
    args.url = args.url.rstrip("/")
    if args.initialize and args.command != "apply":
        parser.error("--initialize は apply だけで使えます")
    if args.command != "items" and not args.file:
        parser.error("設定ファイルを指定してください")
    try:
        if args.command == "items":
            return items(args.file)
        if args.file == "-":
            text = sys.stdin.read()
        else:
            with open(args.file, encoding="utf-8") as file:
                text = file.read()
        nodes, devices = load(text)
        if args.only:
            devices = {key: value for key, value in devices.items() if fnmatchcase(key, args.only)}
        if not devices and (args.command != "register" or args.only):
            raise ConfigError("対象の機器がありません")
        return {"register": register, "check": check, "apply": apply}[args.command](args, nodes, devices)
    except BrokenPipeError:  # | head などで表示が途中で閉じられた
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
    except (ConfigError, OSError) as error:
        print(f"設定ファイルの誤り: {error}", file=sys.stderr)
        return 2
    except DeviceError as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
