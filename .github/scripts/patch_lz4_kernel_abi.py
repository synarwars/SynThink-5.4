#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Preserve Linux 5.4's workspace-taking LZ4 ABI over upstream 1.11.1."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
lz4_c = root / "lib/lz4/lz4.c"
header = root / "include/linux/lz4.h"
kernel_wrapper = root / "lib/lz4/lz4_kern.c"
crypto = root / "crypto/lz4.c"
for path in (lz4_c, header, kernel_wrapper, crypto):
    if not path.is_file():
        raise SystemExit("missing LZ4 ABI input: " + str(path))

def guard_function(source, signature):
    if source.count(signature) != 1:
        raise SystemExit("expected exactly one upstream convenience wrapper: " + signature)
    start = source.index(signature)
    if source[max(0, start - 80):start].rstrip().endswith("#ifndef __KERNEL__"):
        return source
    brace = source.find("{", start)
    if brace < 0:
        raise SystemExit("missing function body: " + signature)
    depth = 0
    end = -1
    for i in range(brace, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end < 0:
        raise SystemExit("unbalanced function body: " + signature)
    block = source[start:end]
    return source[:start] + "#ifndef __KERNEL__\n" + block + "\n#endif /* !__KERNEL__ */" + source[end:]

# These upstream convenience wrappers allocate LZ4_stream_t on the kernel stack.
# The kernel must use the workspace-taking ABI and extState entry points instead.
s = lz4_c.read_text(errors="replace")
for signature in (
    "int LZ4_compress_fast(const char* src, char* dest, int srcSize, int dstCapacity, int acceleration)",
    "int LZ4_compress_default(const char* src, char* dst, int srcSize, int dstCapacity)",
    "int LZ4_compress_destSize(const char* src, char* dst, int* srcSizePtr, int targetDstSize)",
    "int LZ4_compress_limitedOutput(const char* source, char* dest, int inputSize, int maxOutputSize)",
    "int LZ4_compress(const char* src, char* dest, int srcSize)",
):
    s = guard_function(s, signature)
lz4_c.write_text(s)

h = header.read_text(errors="replace")
prototypes = (
    ("LZ4LIB_API int LZ4_compress_default(const char* src, char* dst, int srcSize, int dstCapacity);",
     "LZ4LIB_API int LZ4_compress_default(const char* src, char* dst, int srcSize, int dstCapacity, void* wrkmem);"),
    ("LZ4LIB_API int LZ4_compress_fast (const char* src, char* dst, int srcSize, int dstCapacity, int acceleration);",
     "LZ4LIB_API int LZ4_compress_fast (const char* src, char* dst, int srcSize, int dstCapacity, int acceleration, void* wrkmem);"),
    ("LZ4LIB_API int LZ4_compress_destSize(const char* src, char* dst, int* srcSizePtr, int targetDstSize);",
     "LZ4LIB_API int LZ4_compress_destSize(const char* src, char* dst, int* srcSizePtr, int targetDstSize, void* wrkmem);"),
)
for old, new in prototypes:
    if h.count(old) != 1:
        raise SystemExit("Linux 5.4 LZ4 prototype anchor missing/ambiguous: " + old)
    h = h.replace(old, new, 1)

if h.count("#define LZ4_MEM_COMPRESS LZ4_STREAMSIZE") != 1:
    raise SystemExit("LZ4_MEM_COMPRESS legacy workspace-size anchor missing/ambiguous")
h = h.replace("#define LZ4_MEM_COMPRESS LZ4_STREAMSIZE", "#define LZ4_MEM_COMPRESS 16416", 1)

# Remove the function-like compatibility macros; exported functions now have the
# exact Linux 5.4 prototypes and can be linked by prebuilt vendor modules.
lines = h.splitlines()
filtered = []
skip_continuation = False
removed = set()
for line in lines:
    stripped = line.strip()
    if skip_continuation:
        skip_continuation = False
        continue
    if stripped.startswith("#define LZ4_compress_default("):
        removed.add("default")
        skip_continuation = True
        continue
    if stripped.startswith("#define LZ4_compress_fast("):
        removed.add("fast")
        skip_continuation = True
        continue
    filtered.append(line)
if removed != {"default", "fast"}:
    raise SystemExit("expected both temporary LZ4 function macros before ABI restoration")
h = "\n".join(filtered) + "\n"
header.write_text(h)

k = kernel_wrapper.read_text(errors="replace")
old_exports = """EXPORT_SYMBOL(LZ4_compress_fast_extState);
EXPORT_SYMBOL(LZ4_compress_default);
EXPORT_SYMBOL(LZ4_compress_destSize);"""
if k.count(old_exports) != 1:
    raise SystemExit("LZ4 kernel export anchor missing/ambiguous")
wrappers = """EXPORT_SYMBOL(LZ4_compress_fast_extState);

/* Preserve the Linux 5.4 workspace-taking ABI for in-tree and vendor modules. */
int LZ4_compress_default(const char *src, char *dst, int srcSize,
                         int dstCapacity, void *wrkmem)
{
    return LZ4_compress_fast_extState(wrkmem, src, dst, srcSize,
                                      dstCapacity, LZ4_ACCELERATION_DEFAULT);
}
EXPORT_SYMBOL(LZ4_compress_default);

int LZ4_compress_fast(const char *src, char *dst, int srcSize,
                      int dstCapacity, int acceleration, void *wrkmem)
{
    return LZ4_compress_fast_extState(wrkmem, src, dst, srcSize,
                                      dstCapacity, acceleration);
}
EXPORT_SYMBOL(LZ4_compress_fast);

int LZ4_compress_destSize(const char *src, char *dst, int *srcSizePtr,
                          int targetDstSize, void *wrkmem)
{
    return LZ4_compress_destSize_extState(wrkmem, src, dst, srcSizePtr,
                                          targetDstSize, LZ4_ACCELERATION_DEFAULT);
}
EXPORT_SYMBOL(LZ4_compress_destSize);"""
k = k.replace(old_exports, wrappers, 1)
kernel_wrapper.write_text(k)

c = crypto.read_text(errors="replace")
macro = """#define LZ4_compress_default(src,dst,srcSize,dstCap,wrkmem) \\
    LZ4_compress_fast_extState((wrkmem),(src),(dst),(srcSize),(dstCap),1)
"""
if c.count(macro) != 1:
    raise SystemExit("crypto/lz4.c temporary function macro missing/ambiguous")
c = c.replace(macro, "", 1)
crypto.write_text(c)

# Verify signatures, wrappers, and absence of the upstream stack convenience
# definitions in the kernel build.
h = header.read_text(errors="replace")
k = kernel_wrapper.read_text(errors="replace")
s = lz4_c.read_text(errors="replace")
c = crypto.read_text(errors="replace")
checks = {
    "Linux 5.4 default workspace prototype": "LZ4_compress_default(const char* src, char* dst, int srcSize, int dstCapacity, void* wrkmem)" in h,
    "Linux 5.4 fast workspace prototype": "LZ4_compress_fast (const char* src, char* dst, int srcSize, int dstCapacity, int acceleration, void* wrkmem)" in h,
    "Linux 5.4 destSize workspace prototype": "LZ4_compress_destSize(const char* src, char* dst, int* srcSizePtr, int targetDstSize, void* wrkmem)" in h,
    "default wrapper forwards to extState": "LZ4_compress_fast_extState(wrkmem, src, dst, srcSize" in k,
    "fast wrapper forwards to extState": "int LZ4_compress_fast(const char *src" in k and "dstCapacity, acceleration);" in k,
    "destSize wrapper forwards to extState": "LZ4_compress_destSize_extState(wrkmem, src, dst, srcSizePtr" in k,
    "fast wrapper symbol exported": "EXPORT_SYMBOL(LZ4_compress_fast);" in k,
    "crypto caller retains workspace API": "LZ4_compress_default" in c and "LZ4_compress_fast_extState" not in c,
    "upstream stack wrappers guarded": s.count("#ifndef __KERNEL__") >= 5,
    "workspace size preserved": "#define LZ4_MEM_COMPRESS 16416" in h,
}
for name, ok in checks.items():
    print(("PASS: " if ok else "FAIL: ") + name)
if not all(checks.values()):
    raise SystemExit("Linux 5.4 LZ4 ABI compatibility validation failed")
print("Restored Linux 5.4 workspace ABI while retaining upstream LZ4 1.11.1 extState implementation.")
