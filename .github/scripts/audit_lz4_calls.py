#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Audit in-tree callers of the LZ4 1.11.1 kernel compatibility API."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
out = Path(sys.argv[2])
if not (root / "lib/lz4/lz4.c").is_file():
    raise SystemExit("missing upstream LZ4 implementation")
if not (root / "lib/lz4/lz4_kern.c").is_file():
    raise SystemExit("missing LZ4 kernel export wrapper")
if not (root / "include/linux/lz4.h").is_file():
    raise SystemExit("missing Linux LZ4 compatibility header")

apis = {
    "LZ4_compress_default": re.compile(r"\bLZ4_compress_default\s*\("),
    "LZ4_compress_fast": re.compile(r"\bLZ4_compress_fast\s*\("),
    "LZ4_compress_destSize": re.compile(r"\bLZ4_compress_destSize\s*\("),
    "LZ4_decompress_fast": re.compile(r"\bLZ4_decompress_fast\s*\("),
    "LZ4_decompress_fast_continue": re.compile(r"\bLZ4_decompress_fast_continue\s*\("),
    "LZ4_decompress_fast_usingDict": re.compile(r"\bLZ4_decompress_fast_usingDict\s*\("),
}
skip_parts = {".git", "out", "Documentation", "tools"}
implementation = {
    "lib/lz4/lz4.c",
    "lib/lz4/lz4_kern.c",
    "lib/lz4/lz4.h",
    "include/linux/lz4.h",
}
hits = {name: [] for name in apis}
for path in root.rglob("*"):
    if not path.is_file() or path.suffix not in (".c", ".h", ".cc", ".cpp"):
        continue
    rel = path.relative_to(root)
    if any(part in skip_parts for part in rel.parts):
        continue
    rels = rel.as_posix()
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        continue
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("/*") or stripped.startswith("*") or stripped.startswith("//"):
            continue
        for name, pattern in apis.items():
            if pattern.search(line):
                if rels in implementation:
                    # Definitions and symbol exports are not caller sites.
                    if rels == "lib/lz4/lz4_kern.c" and ("EXPORT_SYMBOL" in line or re.search(r"^\\s*int\\s+" + re.escape(name) + r"\\s*\\(", line)):
                        continue
                    if rels == "lib/lz4/lz4.c" and re.search(r"^\s*(?:int|void)\s+" + re.escape(name) + r"\s*\(", line):
                        continue
                    if rels.endswith("lz4.h"):
                        continue
                hits[name].append(f"{rels}:{number}: {stripped[:240]}")

header = (root / "include/linux/lz4.h").read_text(errors="replace")
crypto = (root / "crypto/lz4.c").read_text(errors="replace")
wrapper = (root / "lib/lz4/lz4_kern.c").read_text(errors="replace")
upstream = (root / "lib/lz4/lz4.c").read_text(errors="replace")
report = [
    "SynThink in-tree LZ4 1.11.1 API callsite audit",
    "Upstream implementation: lib/lz4/lz4.c",
    "Kernel wrapper: lib/lz4/lz4_kern.c",
    "Linux 5.4 workspace-taking prototypes preserved: "
    + str(all(token in header for token in (
        "LZ4_compress_default(const char* src, char* dst, int srcSize, int dstCapacity, void* wrkmem)",
        "LZ4_compress_fast (const char* src, char* dst, int srcSize, int dstCapacity, int acceleration, void* wrkmem)",
        "LZ4_compress_destSize(const char* src, char* dst, int* srcSizePtr, int targetDstSize, void* wrkmem)",
    ))),
    "Kernel default/fast/destSize wrappers forward to upstream extState: "
    + str(all(token in wrapper for token in (
        "LZ4_compress_fast_extState(wrkmem, src, dst, srcSize",
        "LZ4_compress_destSize_extState(wrkmem, src, dst, srcSizePtr",
        "EXPORT_SYMBOL(LZ4_compress_fast);",
    ))),
    "Upstream stack-allocating convenience wrappers excluded from kernel: "
    + str(upstream.count("#ifndef __KERNEL__") >= 5),
    "crypto/lz4.c uses upstream LZ4_sizeofState workspace sizing: "
    + str("LZ4_MEM_COMPRESS LZ4_sizeofState()" in crypto and "LZ4_compress_fast_extState" not in crypto),
]
for name in apis:
    report.append(f"Callsites for {name}: {len(hits[name])}")
    report.extend(hits[name] or ["  none outside implementation/header"])
deprecated = sum(len(hits[name]) for name in (
    "LZ4_decompress_fast", "LZ4_decompress_fast_continue", "LZ4_decompress_fast_usingDict"
))
report.append("Deprecated fast-decompress callsites outside implementation/header: " + str(deprecated))
report.append("Large-stack convenience wrappers are present upstream; use the callsite list above to establish whether any kernel caller reaches them.")
out.write_text("\n".join(report) + "\n")
print(out.read_text())
