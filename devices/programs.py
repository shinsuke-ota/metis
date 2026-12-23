"""Which programs a node may run on its host.

A plugin that runs programs only accepts executables inside the allowed
directories: those saved in the node settings (``/setup``, "プログラムを実行できる
ディレクトリ"), plus any listed in the ``METIS_PROCESS_ALLOWED_DIRS`` environment
variable (``:``-separated). With neither, nothing can run.
"""
import os
import shlex
from pathlib import Path


# Set by the node from its saved configuration.
configured_dirs = []


def allowed_dirs():
    value = os.getenv("METIS_PROCESS_ALLOWED_DIRS", "")
    items = [*configured_dirs, *(item for item in value.split(os.pathsep) if item.strip())]
    return list(dict.fromkeys(Path(item).resolve() for item in items))


def validate_dirs(items):
    """Check a list of directories for the node settings; returns them cleaned."""
    if not isinstance(items, list) or len(items) > 20:
        raise ValueError("ディレクトリは 20 個までの一覧で指定してください")
    cleaned = []
    for item in items:
        if not isinstance(item, str) or "\0" in item or len(item) > 1000:
            raise ValueError("ディレクトリのパスが無効です")
        item = item.strip()
        if not item:
            continue
        path = Path(item)
        if not path.is_absolute():
            raise ValueError(f"{item}: 絶対パスで指定してください")
        if path.resolve() == Path("/"):
            raise ValueError("/ 全体は許可できません")
        if not path.is_dir():
            raise ValueError(f"{item}: このホストにディレクトリがありません")
        cleaned.append(item)
    return cleaned


def parse_command(value, label):
    """Accept a command as an argument list or a shell-like string; return the list."""
    if isinstance(value, str):
        try:
            value = shlex.split(value)
        except ValueError as exc:
            raise ValueError(f"{label}: コマンドを解釈できません: {exc}") from None
    if (not isinstance(value, list) or not value or len(value) > 100
            or not all(isinstance(part, str) and part and "\0" not in part and len(part) < 1000 for part in value)):
        raise ValueError(f"{label}: command は空でない文字列の配列です（例 [\"/opt/nestdaq/bin/start_device.sh\", \"Sampler\"]）")
    return list(value)


def check_command(command, label):
    """Raise ValueError unless command[0] is an executable inside an allowed directory."""
    roots = allowed_dirs()
    if not roots:
        raise ValueError(f"{label}: このノードの設定で「プログラムを実行できるディレクトリ」が空のため、プログラムを登録できません")
    executable = Path(command[0])
    if not executable.is_absolute():
        raise ValueError(f"{label}: 実行ファイルは絶対パスで指定してください")
    resolved = executable.resolve()
    if not any(resolved.is_relative_to(root) for root in roots):
        raise ValueError(f"{label}: {resolved} は許可されたディレクトリ（{', '.join(map(str, roots))}）の外です")
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise ValueError(f"{label}: {resolved} は実行できるファイルではありません")
    return command
