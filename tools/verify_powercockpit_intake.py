#!/usr/bin/env python3
"""Verify retained extraction hashes without running recovered programs."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.output.resolve()
    summary = json.loads((root / "summary.json").read_text())
    archives = json.loads((root / "archives.json").read_text())
    if len(archives) != summary["archives"] or any(a["status"] != "unpacked" for a in archives):
        raise SystemExit("Archive extraction incomplete")
    checked = 0
    with (root / "members.jsonl").open() as stream:
        for line in stream:
            item = json.loads(line)
            if "sha256" not in item:
                continue
            path = root / item["root"] / item["path"]
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise SystemExit("Unexpected link or escaped member")
            digest = hashlib.sha256()
            with path.open("rb") as data:
                for block in iter(lambda: data.read(1024 * 1024), b""):
                    digest.update(block)
            if path.stat().st_size != item["size"] or digest.hexdigest() != item["sha256"]:
                raise SystemExit(f"Member verification failed: {item['path']}")
            checked += 1
    print(json.dumps({"status": "verified", "archives": len(archives),
                      "rpm_count": sum("rpm" in a for a in archives),
                      "materialized_files_checked": checked}))


if __name__ == "__main__":
    main()
