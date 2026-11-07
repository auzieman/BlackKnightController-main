#!/usr/bin/env python3
"""Read-only media intake: unpack RPM/CPIO and nested archives without installers.

Use a separate private output directory on a worker. Symlinks, devices and
archive ownership are recorded as metadata, never activated on the host.
"""
import argparse
import bz2
from collections import Counter
import gzip
import hashlib
import json
import lzma
from pathlib import Path, PurePosixPath
import stat
import struct
import tarfile
import zipfile


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


class Intake:
    def __init__(self, output, max_bytes):
        self.output = output
        self.max_bytes = max_bytes
        self.total = 0
        self.members = []
        self.archives = []

    def destination(self, root, name):
        name = name.removeprefix("./")
        parts = PurePosixPath(name)
        if parts.is_absolute() or ".." in parts.parts or "\x00" in name:
            raise ValueError(f"Unsafe archive member: {name!r}")
        destination = root.joinpath(*parts.parts)
        if not destination.resolve().is_relative_to(root.resolve()):
            raise ValueError("Archive member escapes extraction root")
        return destination

    def save(self, root, name, data, mode=0o644, **metadata):
        path = self.destination(root, name)
        record = {"root": str(root.relative_to(self.output)), "path": name,
                  "original_mode": oct(mode), **metadata}
        if stat.S_ISDIR(mode):
            path.mkdir(parents=True, exist_ok=True)
        elif stat.S_ISLNK(mode):
            record["link_target"] = data.decode("utf-8", "replace")
            record["materialized"] = False
        elif stat.S_IFMT(mode) not in (0, stat.S_IFREG):
            record["materialized"] = False
        else:
            self.total += len(data)
            if self.total > self.max_bytes:
                raise ValueError("Extraction byte budget exceeded")
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                raise ValueError(f"Duplicate archive file: {path}")
            path.write_bytes(data)
            # Make source readable, but never turn recovered scripts/binaries
            # into executable host programs or reproduce setuid/setgid bits.
            path.chmod(0o600)
            record.update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
        self.members.append(record)

    @staticmethod
    def rpm_header(stream):
        header = stream.read(16)
        if len(header) != 16 or header[:4] != b"\x8e\xad\xe8\x01":
            raise ValueError("Invalid RPM header")
        count, size = struct.unpack(">II", header[8:16])
        if count > 100000 or size > 64 * 1024 * 1024:
            raise ValueError("Unreasonable RPM header size")
        entries = stream.read(count * 16)
        store = stream.read(size)
        if len(entries) != count * 16 or len(store) != size:
            raise ValueError("Truncated RPM header")
        result = {}
        for pos in range(0, len(entries), 16):
            tag, kind, offset, length = struct.unpack(">IIII", entries[pos:pos + 16])
            if kind in (6, 8, 9):
                values = store[offset:].split(b"\0", length)[:length]
                result[tag] = [v.decode("utf-8", "replace") for v in values]
        return result

    def cpio(self, stream, root):
        hardlinks = {}
        while True:
            header = stream.read(110)
            if len(header) != 110 or header[:6] not in (b"070701", b"070702"):
                raise ValueError("Unsupported/truncated CPIO payload; expected newc")
            fields = [int(header[i:i + 8], 16) for i in range(6, 110, 8)]
            inode, mode, uid, gid, nlink, mtime, size, major, minor, _, _, namesize, _ = fields
            if size > self.max_bytes or namesize > 65536 or namesize < 1:
                raise ValueError("Unreasonable CPIO member size")
            rawname = stream.read(namesize)
            stream.read(-(110 + namesize) % 4)
            name = rawname.rstrip(b"\0").decode("utf-8", "surrogateescape")
            if name == "TRAILER!!!":
                break
            data = stream.read(size)
            if len(data) != size:
                raise ValueError("Truncated CPIO member")
            stream.read(-size % 4)
            metadata = dict(inode=inode, uid=uid, gid=gid, nlink=nlink,
                            mtime=mtime, device=[major, minor])
            if stat.S_ISREG(mode) and nlink > 1:
                group = hardlinks.setdefault((major, minor, inode), {"source": None, "pending": []})
                if size:
                    self.save(root, name, data, mode, **metadata)
                    group["source"] = self.destination(root, name)
                else:
                    group["pending"].append((name, mode, metadata))
            else:
                self.save(root, name, data, mode, **metadata)
        # newc often puts shared inode data in the last pathname. Materialize
        # independent readable copies after the payload, never empty aliases.
        for group in hardlinks.values():
            data = group["source"].read_bytes() if group["source"] else b""
            for name, mode, metadata in group["pending"]:
                self.save(root, name, data, mode, **metadata,
                          hardlink_reference=str(group["source"].relative_to(root)) if group["source"] else None)

    def unpack(self, path, root, depth=0):
        if depth > 4:
            return
        record = {"source": str(path), "sha256": sha(path), "depth": depth}
        root.mkdir(parents=True, exist_ok=False)
        before = len(self.members)
        try:
            if path.suffix.lower() == ".rpm":
                with path.open("rb") as stream:
                    if stream.read(4) != b"\xed\xab\xee\xdb":
                        raise ValueError("Invalid RPM lead")
                    stream.seek(96)
                    self.rpm_header(stream)
                    stream.seek((-stream.tell()) % 8, 1)
                    tags = self.rpm_header(stream)
                    record["rpm"] = {name: tags.get(tag, []) for name, tag in
                                     [("name", 1000), ("version", 1001), ("release", 1002),
                                      ("license", 1014), ("arch", 1022),
                                      ("payload_format", 1124), ("payload_compressor", 1125)]}
                    # Retain scriptlets as text references; never execute them.
                    record["scriptlets"] = {str(tag): tags[tag] for tag in
                                            (1023, 1024, 1025, 1026, 1065) if tag in tags}
                    magic = stream.read(6)
                    stream.seek(-len(magic), 1)
                    if magic.startswith(b"\x1f\x8b"):
                        payload = gzip.GzipFile(fileobj=stream)
                    elif magic.startswith(b"BZh"):
                        payload = bz2.BZ2File(stream)
                    elif magic.startswith(b"\xfd7zXZ"):
                        payload = lzma.LZMAFile(stream)
                    elif magic.startswith(b"07070"):
                        payload = stream
                    else:
                        raise ValueError(f"Unsupported RPM payload magic: {magic.hex()}")
                    self.cpio(payload, root)
            elif tarfile.is_tarfile(path):
                with tarfile.open(path) as archive:
                    for member in archive:
                        if member.size > self.max_bytes:
                            raise ValueError("Unreasonable tar member size")
                        if member.isfile():
                            data = archive.extractfile(member).read()
                            mode = stat.S_IFREG | member.mode
                        elif member.isdir():
                            data, mode = b"", stat.S_IFDIR | member.mode
                        else:
                            data, mode = member.linkname.encode(), stat.S_IFLNK | member.mode
                        self.save(root, member.name, data, mode, uid=member.uid,
                                  gid=member.gid, mtime=member.mtime)
            elif zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as archive:
                    for member in archive.infolist():
                        if member.file_size > self.max_bytes:
                            raise ValueError("Unreasonable ZIP member size")
                        mode = (member.external_attr >> 16) or (stat.S_IFDIR if member.is_dir() else stat.S_IFREG)
                        self.save(root, member.filename, archive.read(member), mode)
            else:
                raise ValueError("Opaque or unsupported archive")
            record.update(status="unpacked", members=len(self.members) - before)
        except Exception as exc:
            record.update(status="failed", error=str(exc), members=len(self.members) - before)
        self.archives.append(record)
        # Archive nesting is indexed separately; opaque binaries are not decoded.
        if record["status"] == "unpacked":
            nested = [p for p in root.rglob("*") if p.is_file() and is_archive(p)]
            for index, child in enumerate(nested):
                self.unpack(child, self.output / "nested" / f"{len(self.archives):05d}-{index:04d}", depth + 1)


def is_archive(path):
    # Source trees contain plain text files such as Makefile.RPM. A suffix
    # alone must not turn those references into failed package extractions.
    if path.suffix.lower() == ".rpm":
        with path.open("rb") as stream:
            return stream.read(4) == b"\xed\xab\xee\xdb"
    return path.name.lower().endswith((".rpm", ".tar", ".tgz", ".tar.gz", ".tar.bz2", ".tar.xz", ".zip"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--media", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-gib", type=int, default=8)
    args = parser.parse_args()
    media, output = args.media.resolve(), args.output.resolve()
    if output.is_relative_to(media) or media.is_relative_to(output):
        parser.error("Media and extraction output must be separate trees")
    output.mkdir(parents=True, exist_ok=False)
    intake = Intake(output, args.max_gib * 1024 ** 3)
    inventory = [{"path": str(p.relative_to(media)), "size": p.stat().st_size, "sha256": sha(p)}
                 for p in sorted(media.rglob("*")) if p.is_file()]
    archives = [media / item["path"] for item in inventory if is_archive(media / item["path"])]
    for index, path in enumerate(archives):
        intake.unpack(path, output / "packages" / f"{index:04d}-{path.name}")
    (output / "media-inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    (output / "archives.json").write_text(json.dumps(intake.archives, indent=2) + "\n")
    with (output / "members.jsonl").open("w") as stream:
        for item in intake.members:
            stream.write(json.dumps(item) + "\n")
    summary = {"media": str(media), "output": str(output), "media_files": len(inventory),
               "media_bytes": sum(i["size"] for i in inventory),
               "archive_status": dict(Counter(a["status"] for a in intake.archives)),
               "archives": len(intake.archives), "member_records": len(intake.members),
               "extracted_bytes": intake.total,
               "execution": "No recovered installer, scriptlet, binary or service was executed",
               "links": "Links and special files retained as metadata only; original modes recorded"}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return int(any(a["status"] != "unpacked" for a in intake.archives))


if __name__ == "__main__":
    raise SystemExit(main())
