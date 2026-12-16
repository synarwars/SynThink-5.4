#!/usr/bin/env python3
"""Write a compact, deterministic provenance manifest for a SynThink build."""
import hashlib
import os
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
variant = sys.argv[3]
source_sha = sys.argv[4] if len(sys.argv) > 4 else "unavailable"
commit = os.environ.get("GITHUB_SHA", "unavailable")
workflow = os.environ.get("GITHUB_WORKFLOW", "unavailable")
run_id = os.environ.get("GITHUB_RUN_ID", "unavailable")
run_number = os.environ.get("GITHUB_RUN_NUMBER", "unavailable")
paths = [
    "out/.config",
    "out/arch/arm64/boot/Image.gz-dtb",
    "drivers/input/touchscreen/nt36xxx_los/nt36xxx.c",
    "drivers/input/touchscreen/focaltech_touch_mi/focaltech_core.c",
    "drivers/input/touchscreen/focaltech_touch_mi/focaltech_ex_fun.c",
    "techpack/display/msm/dsi/dsi_panel.c",
    "techpack/display/msm/dsi/dsi_panel.h",
    "techpack/display/msm/sde/sde_connector.c",
    "techpack/display/msm/sde/sde_connector.h",
    "lib/lz4/lz4.c",
    "lib/lz4/lz4.h",
    "lib/lz4/lz4_kern.c",
    "include/linux/lz4.h",
    "drivers/misc/ntsync.c",
    "include/uapi/linux/ntsync.h",
    "drivers/cpufreq/cpufreq_walt.c",
    "drivers/cpufreq/cpu_input_boost.c",
]
def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

lines = [
    "SynThink 5.4 build reproducibility manifest",
    f"Variant: {variant}",
    f"Kernel release: 5.4.302-SynThink",
    f"Source archive SHA256: {source_sha}",
    f"Repository commit: {commit}",
    f"Workflow: {workflow}",
    f"Actions run ID: {run_id}",
    f"Actions run number: {run_number}",
    "",
    "Selected source/configuration SHA256 (missing paths are explicitly marked):",
]
for rel in paths:
    p = root / rel
    lines.append(f"{sha(p) if p.is_file() else 'MISSING'}  {rel}")
lines += ["", "Build outputs SHA256:"]
for p in sorted(out.glob("*.zip")) + sorted(out.glob("*.ko")) + sorted(out.glob("Image*")):
    if p.is_file():
        lines.append(f"{sha(p)}  {p.name}")
out.mkdir(parents=True, exist_ok=True)
(out / "REPRODUCIBILITY-MANIFEST.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
