"""Which programs a node may run on its host, decided on the host itself.

The settings screens are open to everyone who can reach a node, so a plugin that
runs programs only accepts executables inside the directories listed in the
host's ``METIS_PROCESS_ALLOWED_DIRS`` environment variable (``:``-separated).
"""
import os
import shlex
from pathlib import Path


def allowed_dirs():
    value = os.getenv("METIS_PROCESS_ALLOWED_DIRS", "")
    return [Path(item).resolve() for item in value.split(os.pathsep) if item.strip()]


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
        raise ValueError(f"{label}: このホストでは METIS_PROCESS_ALLOWED_DIRS が設定されていないため、プログラムを登録できません")
    executable = Path(command[0])
    if not executable.is_absolute():
        raise ValueError(f"{label}: 実行ファイルは絶対パスで指定してください")
    resolved = executable.resolve()
    if not any(resolved.is_relative_to(root) for root in roots):
        raise ValueError(f"{label}: {resolved} は許可されたディレクトリ（{', '.join(map(str, roots))}）の外です")
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise ValueError(f"{label}: {resolved} は実行できるファイルではありません")
    return command
