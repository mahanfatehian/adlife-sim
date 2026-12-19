"""Build a relocatable AdLife tree: a private Python plus the installed package.

The tree does not use the machine's Python. Each operating system builds its own
tree because the interpreter is native.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from launchers import unix_launcher, windows_launcher

ROOT = Path(__file__).resolve().parents[1]
PYTHON_VERSION = "3.12.11"


def _run(command: list[str], *, cwd: Path | None = None) -> str:
    completed = subprocess.run(
        command,
        cwd=cwd or ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    return completed.stdout


def python_prefix(executable: Path) -> Path:
    if executable.parent.name.lower() == "bin":
        return executable.parent.parent
    return executable.parent


def build_tree(destination: Path) -> Path:
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    _run(["uv", "build", "--no-sources", "--wheel"])
    wheels = sorted((ROOT / "dist").glob("adlife_sim-*.whl"))
    if not wheels:
        raise SystemExit("uv build did not write a wheel")
    wheel = wheels[-1]
    _run(["uv", "python", "install", PYTHON_VERSION])
    found = (
        _run(
            [
                "uv",
                "python",
                "find",
                "--managed-python",
                "--directory",
                str(destination),
                PYTHON_VERSION,
            ]
        )
        .strip()
        .splitlines()[-1]
    )
    source = python_prefix(Path(found))
    shutil.copytree(source, destination / "python", symlinks=False)
    site = destination / "site-packages"
    site.mkdir()
    copied = destination / "python" / ("python.exe" if os.name == "nt" else "bin/python3")
    _run(
        [
            "uv",
            "pip",
            "install",
            "--python",
            str(copied),
            "--target",
            str(site),
            "--link-mode",
            "copy",
            str(wheel),
        ]
    )
    bindir = destination / "bin"
    bindir.mkdir()
    (bindir / "adlife.cmd").write_bytes(windows_launcher().encode("ascii"))
    unix = bindir / "adlife"
    unix.write_bytes(unix_launcher().encode("ascii"))
    unix.chmod(0o755)
    version = "0.1.0"
    for line in (ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines():
        if line.startswith("version = "):
            version = line.split('"', 2)[1]
            break
    (destination / "VERSION").write_text(version + "\n", encoding="ascii")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()
    print(build_tree(args.dest))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
