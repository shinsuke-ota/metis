"""Programs started by METIS on the summary page."""
from devices.summary import DEFAULTS, card, checks, row, state_cell, table, text

ORDER = 60


def program_state(program, connected):
    if not connected:
        return state_cell("unknown", "切断")
    if program.get("running"):
        return state_cell("healthy", "稼働中")
    if program.get("unexpected_exit"):
        return state_cell("critical", "異常終了")
    return state_cell("off", "停止")


def programs(devices):
    return [(f"{d['id']}/{p['name']}", d, p) for d in devices
            for p in (d["monitors"].get("processes") or {}).get("processes") or []]


def options(devices):
    return [checks("programs", "プログラム", [(key, f"{p.get('label') or p['name']}（{d['name']}）")
                                         for key, d, p in programs(devices)])]


def cards(devices, chosen=DEFAULTS):
    rows = [row([p.get("label") or p["name"], d["name"], program_state(p, d["connected"])], d)
            for key, d, p in programs(devices) if key not in chosen.hidden("programs")]
    return [card("プロセス", devices, [table(["プログラム", "機器", "状態"], rows) if rows else
                                   text("表示するプログラムはありません")])]


def problems(device):
    programs = (device["monitors"].get("processes") or {}).get("processes") or []
    return [(f"exit:{p['name']}", "critical",
             f"{p.get('label') or p['name']} が予期せず終了（終了コード {p.get('exit_code')}）")
            for p in programs if p.get("unexpected_exit")]
