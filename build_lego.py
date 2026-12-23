"""Build the pinned Windows ACME tool without DNS providers."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZipInfo


MODULE = "github.com/go-acme/lego/v5@v5.10.3"
TAGS = "urfave_cli_no_template,ozzo_validation_no_template,grpcnotrace,validator_novalidatefn,lego_dnslight"
TOOLCHAIN = "go1.27.5.windows-amd64.zip"


EXE_SHA256 = "2702bb3e5c578539ca8ebe4f49018fa5955399f6d3095fd19fee33bc8064c9b5"
ZIP_SHA256 = "34e1b4128ed40114411e1f2ec58e7100dc1cfa79e323b0e3a0feb38080591af2"
NOTICE_SHA256 = "8461206228be4a22b6bc2dc36a1da2ffcb031ce9cb6554ae83acc50d77f81609"
SOURCE_SUM = "h1:qGdwD9ORlBTNAtvYXsi4Bf9PQqSTSNkd+n1RATtYjic="


def check(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected SHA-256 for {path.name}")


def verify_modules(metadata, notices):
    lines = [line.strip() for line in metadata.splitlines()]
    modules = sorted("Module " + " ".join(line.split()[1:]) for line in lines if line.startswith("dep\t"))
    inventory = sorted(line for line in notices.splitlines() if line.startswith("Module ") and " h1:" in line)
    if len(modules) != 36 or modules != inventory or any(line.startswith("=>") for line in lines):
        raise ValueError("Linked modules differ from NOTICE.txt")
    main = MODULE.replace("@", "\t")
    if f"build\t-tags={TAGS}" not in lines or f"mod\t{main}\t{SOURCE_SUM}" not in lines:
        raise ValueError("Unexpected lego profile or main module")


def build(work, destination):
    notice = Path(__file__).with_name("NOTICE.txt")
    check(notice, NOTICE_SHA256)
    archive = work / TOOLCHAIN
    subprocess.run(["curl.exe", "-fsSL", "--retry", "3", "-o", archive,
                    f"https://go.dev/dl/{TOOLCHAIN}"], check=True)
    check(archive, "d32fac0b088b92c35df5c230fd5e8a71f3b68c5196c5c53dd349cbcb989e1847")
    with ZipFile(archive) as source:
        source.extractall(work)

    # Isolate module downloads and compilation from user settings and caches.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GO", "CGO_"))}
    env.update(GOENV="off", GOWORK="off", GOTOOLCHAIN="local", CGO_ENABLED="0",
               GOPATH=str(work / "deps"), GOCACHE=str(work / "cache"),
               GOBIN=str(work), GOPROXY="https://proxy.golang.org", GOSUMDB="sum.golang.org")
    go = work / "go/bin/go.exe"
    module = json.loads(subprocess.check_output(
        [go, "mod", "download", "-json", MODULE], cwd=work, env=env))
    if module["Sum"] != SOURCE_SUM:
        raise ValueError("Unexpected lego source")
    subprocess.run([go, "install", "-trimpath", "-tags", TAGS, "-ldflags",
                    "-s -w -X main.version=5.10.3", MODULE], cwd=work, env=env, check=True)
    exe = work / "lego.exe"
    check(exe, EXE_SHA256)
    metadata = subprocess.check_output([go, "version", "-m", exe], cwd=work, env=env, text=True)
    verify_modules(metadata, notice.read_text(encoding="utf-8"))

    # Fixed order, DOS timestamp and attributes. Store bytes without a host compressor.
    with ZipFile(destination, "x") as output:
        for path in (Path(module["Dir"]) / "LICENSE", exe):
            entry = ZipInfo(path.name)
            entry.create_system = 0
            entry.external_attr = 0x20
            output.writestr(entry, path.read_bytes())
    check(destination, ZIP_SHA256)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New ZIP file to create")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="pc-lego-") as folder:
        build(Path(folder), args.output)
