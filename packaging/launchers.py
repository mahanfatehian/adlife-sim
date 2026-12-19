"""Launchers that call the bundled interpreter. They do not look up a system Python."""

from __future__ import annotations


def windows_launcher() -> str:
    # %~dp0 is the bin directory. The interpreter and the installed package sit beside it.
    return (
        "@echo off\r\n"
        "setlocal\r\n"
        "set \"ROOT=%~dp0..\"\r\n"
        "set \"PYTHONPATH=%ROOT%\\site-packages\"\r\n"
        "set \"PYTHONDONTWRITEBYTECODE=1\"\r\n"
        "set \"PYTHONUTF8=1\"\r\n"
        "set \"PYTHONIOENCODING=utf-8\"\r\n"
        "chcp 65001 >nul\r\n"
        "\"%ROOT%\\python\\python.exe\" -c \"import sys; from adlife.cli.app import main; "
        "sys.argv[0] = 'adlife'; main()\" %*\r\n"
    )


def unix_launcher() -> str:
    return (
        "#!/bin/sh\n"
        "set -eu\n"
        'ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)\n'
        'export PYTHONPATH="$ROOT/site-packages"\n'
        "export PYTHONDONTWRITEBYTECODE=1\n"
        "export PYTHONUTF8=1\n"
        "export PYTHONIOENCODING=utf-8\n"
        'exec "$ROOT/python/bin/python3" -c "import sys; from adlife.cli.app import main; '
        "sys.argv[0] = 'adlife'; main()\" \"$@\"\n"
    )
