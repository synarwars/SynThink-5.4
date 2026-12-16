#!/usr/bin/env python3
"""Snapshot/verify the complete in-tree touchscreen driver subtree without modifying it."""
import hashlib
import pathlib
import sys

if len(sys.argv) != 4 or sys.argv[1] not in ("snapshot", "verify"):
    raise SystemExit("usage: audit_touchscreen_immutability.py snapshot|verify KERNEL_ROOT MANIFEST")
mode, root_arg, manifest_arg = sys.argv[1:]
root = pathlib.Path(root_arg).resolve()
tree = root / "drivers/input/touchscreen"
manifest = pathlib.Path(manifest_arg)
if not tree.is_dir():
    raise SystemExit(f"missing touchscreen source tree: {tree}")

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

current = {
    path.relative_to(root).as_posix(): digest(path)
    for path in sorted(tree.rglob("*"))
    if path.is_file()
}
if mode == "snapshot":
    manifest.write_text("".join(f"{sha}  {name}\n" for name, sha in current.items()))
    print(f"Snapshotted {len(current)} touchscreen source files: {manifest}")
else:
    if not manifest.is_file():
        raise SystemExit(f"missing pristine touchscreen manifest: {manifest}")
    expected = {}
    for line in manifest.read_text().splitlines():
        sha, name = line.split("  ", 1)
        expected[name] = sha
    added = sorted(set(current) - set(expected))
    removed = sorted(set(expected) - set(current))
    changed = sorted(name for name in set(current) & set(expected) if current[name] != expected[name])
    if added or removed or changed:
        for label, names in (("ADDED", added), ("REMOVED", removed), ("CHANGED", changed)):
            for name in names:
                print(f"{label}: {name}")
        raise SystemExit("touchscreen driver source changed during CI; refusing candidate build")
    print(f"PASS: all {len(current)} touchscreen source files are byte-identical to the pinned source archive")
