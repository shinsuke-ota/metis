"""NestDAQ on the summary page: one card per NestDAQ, with its run and services."""
from devices.summary import DEFAULTS, card, checks, fact, facts, number, row, table, text, total
from .dataflow import SILENT

ORDER = 10
JOBS = {"start_run": "ラン開始", "stop_run": "ラン停止", "run_hook": "スクリプト実行",
        "auto_run_change": "auto run（ラン切り替え）", "reset_to_idle": "IDLE に戻す"}


def options(devices):
    services = {s["service"] for d in devices for s in (d["monitors"].get("nestdaq") or {}).get("services") or []}
    return [checks("facts", "ランの情報", [("elapsed", "開始からの経過"), ("auto", "auto run"), ("comment", "コメント")]),
            checks("columns", "サービスの項目", [("in", "入力"), ("out", "出力"), ("cpu", "最大 CPU")]),
            checks("services", "サービス", [(name, name) for name in sorted(services)])]


def unix(value):
    try:
        return float(value) if float(value) > 0 else None
    except (TypeError, ValueError):
        return None


def run_number(value):
    return "—" if value in (None, "") else str(value)


def service_row(service):
    counts, instances = service["counts"], service["instances"]
    badges = [{"badge": state, "text": f"{state} {count}"} for state, count in sorted(counts.items())]
    cpu = [i["cpu"] for i in instances if isinstance(i.get("cpu"), (int, float))]
    return row([service["service"], badges,
                number(total(i.get("mb_in") for i in instances), 1),
                number(total(i.get("mb_out") for i in instances), 1),
                number(max(cpu, default=None), 0, "%")])


def cards(devices, chosen=DEFAULTS):
    hidden, result = chosen.hidden("facts"), []
    for device in devices:
        data = device["monitors"].get("nestdaq") or {}
        services = data.get("services") or []
        running = any(s["counts"].get("RUNNING") for s in services)
        live = device["connected"] and data.get("online")
        started = unix(data.get("run_start_unix_time"))
        state = data.get("summary") or "不明"
        interval = data.get("auto_run_seconds")
        run = (fact("ラン番号", run_number(data.get("latest_run_number")), "large") if running else
               fact("次のラン番号", run_number(data.get("run_number")), "large"))
        if not data.get("auto_run_enabled"):
            auto = fact("auto run", "無効")
        elif live and running and started and interval:
            auto = fact("auto run の切り替えまで", until=started + interval)
        else:
            auto = fact("auto run", "有効")
        blocks = [facts(run, fact("状態", {"badge": state, "text": state}, "medium"),
                        fact("開始からの経過", since=started, size="medium") if live and running and started and "elapsed" not in hidden else None,
                        auto if "auto" not in hidden else None,
                        fact("コメント", data["run_comment"])
                        if data.get("run_comment") and "comment" not in hidden else None)]
        job = data.get("job") or {}
        if job.get("status") == "running":
            blocks.append(text(f"{JOBS.get(job['operation'], job['operation'])}の実行中：{job.get('step') or ''}"))
        blocks.append(table(["サービス", "状態", ("in", ">入力 MB/s"), ("out", ">出力 MB/s"), ("cpu", ">最大 CPU")],
                            [{**service_row(s), "stale": not live} for s in services
                             if s["service"] not in chosen.hidden("services")], chosen.hidden("columns")))
        if not services:
            blocks.append(text("プロセスが見つかりません"))
        result.append(card("NestDAQ", [device], blocks, wide=True))
    return result


def problems(device):
    data = device["monitors"].get("nestdaq") or {}
    if not data.get("online"):
        return [("offline", "unknown", f"Redis から読み出せません {data.get('error') or ''}".strip())]
    found = []
    failed = [i["instance"] for s in data.get("services", []) for i in s["instances"] if i["state"] == "ERROR"]
    if failed:
        found.append(("error", "critical", f"ERROR のプロセス：{'、'.join(failed)}"))
    stopped = data.get("no_data") or []
    if stopped:
        found.append(("no_data", "critical" if any(item["kind"] == SILENT for item in stopped) else "warning",
                      "RUNNING なのにデータがない：" + "、".join(f"{item['instance']}（{item['text']}）" for item in stopped)))
    job = data.get("job") or {}
    if job.get("status") == "failed":
        found.append((f"job:{job.get('id')}", "warning",
                      f"{JOBS.get(job['operation'], job['operation'])}に失敗：{job.get('message') or ''}"))
    return found
