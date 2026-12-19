"""Compile the Windows setup executable and append the install tree."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from payload_footer import append_payload

CSC = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def zip_tree(tree: Path, destination: Path) -> None:
    if destination.exists():
        destination.unlink()
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_STORED) as archive:
        for path in tree.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(tree).as_posix())


def compile_stub(destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(CSC),
            "/nologo",
            "/target:winexe",
            "/reference:System.Windows.Forms.dll",
            "/reference:System.IO.Compression.FileSystem.dll",
            f"/out:{destination}",
            str(HERE / "AdLifeSetup.cs"),
        ],
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    work = args.out.parent
    work.mkdir(parents=True, exist_ok=True)
    stub = work / "AdLife-Setup-stub.exe"
    payload = work / "payload.zip"
    compile_stub(stub)
    zip_tree(args.tree, payload)
    append_payload(stub, payload, args.out)
    print(args.out)


if __name__ == "__main__":
    main()
