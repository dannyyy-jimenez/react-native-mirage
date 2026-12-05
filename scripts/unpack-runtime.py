"""Extract regular release files into an empty staging directory."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile

archive, destination = map(Path, sys.argv[1:])
required = {"fantom_tester", "libhermesvm.so", "libjsi.so", "build-metadata.txt"}
files = set()
total = 0
with tarfile.open(archive, "r:gz") as package:
    for member in package:
        name = PurePosixPath(member.name)
        if name.is_absolute() or ".." in name.parts:
            raise SystemExit(f"Unsafe runtime archive path: {name}")
        target = destination / name
        if member.isdir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        total += member.size
        if not member.isfile() or name in files or total > 512 * 1024 * 1024:
            raise SystemExit(f"Invalid or oversized runtime archive entry: {name}")
        files.add(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            source = package.extractfile(member)
            while block := source.read(1024 * 1024):
                output.write(block)

verified = set()
manifest = (destination / "SHA256SUMS").read_text(encoding="utf-8")
for line in manifest.splitlines():
    item = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
    if not item:
        raise SystemExit("Invalid runtime SHA256SUMS entry")
    checksum, file = item.groups()
    name = PurePosixPath(file)
    if name not in files or name in verified:
        raise SystemExit(f"Duplicate or missing runtime manifest entry: {name}")
    with (destination / name).open("rb") as source:
        digest = hashlib.sha256()
        while block := source.read(1024 * 1024):
            digest.update(block)
    if digest.hexdigest() != checksum:
        raise SystemExit(f"Runtime file checksum mismatch: {name}")
    verified.add(name)
if not required <= {str(name) for name in verified}:
    raise SystemExit("Runtime manifest does not cover all required files")
if files - verified - {PurePosixPath(name) for name in ["SHA256SUMS", "LICENSE", "THIRD_PARTY_NOTICES"]}:
    raise SystemExit("Runtime archive contains unmanifested files")
