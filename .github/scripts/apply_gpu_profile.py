#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Select a Beryllium SDM845-v2 KGSL top OPP without changing touch/display paths."""
import glob
import os
import re
import sys

if len(sys.argv) != 3:
    raise SystemExit("usage: apply_gpu_profile.py <kernel-root> <stock596|oc710>")
root, profile = sys.argv[1:]
if profile not in ("stock596", "oc710"):
    raise SystemExit(
        "Unsupported GPU profile. 800 MHz is intentionally rejected: "
        "SDM845-v2 GPUCC tops out at 710 MHz."
    )

# Require Beryllium device trees to use the SDM845-v2 GPU clock controller.
dts = glob.glob(os.path.join(root, "arch/arm64/boot/dts/xiaomi/beryllium/*.dts"))
if not dts:
    raise SystemExit("No Beryllium DTS files found")
includes = "\n".join(open(p, encoding="utf-8").read() for p in dts)
if not ("sdm845-v2.dtsi" in includes or "sdm845-v2.1.dtsi" in includes):
    raise SystemExit("Beryllium DTS does not select SDM845-v2 GPUCC; refusing GPU profile patch")

clk_path = os.path.join(root, "drivers/clk/qcom/gpucc-sdm845.c")
clk = open(clk_path, encoding="utf-8").read()
match = re.search(
    r"static const struct freq_tbl\\s+ftbl_gpu_cc_gx_gfx3d_clk_src_sdm845_v2\\[\\]\\s*=\\s*\\{(.*?)\\n\\s*\\};",
    clk, re.S,
)
if not match:
    raise SystemExit("Could not locate the exact SDM845-v2 GPU clock table")
clock_table = match.group(1)
for freq in (596000000, 710000000):
    if not re.search(rf"F\\({freq},", clock_table):
        raise SystemExit(f"SDM845-v2 GPUCC table is missing supported rate {freq}")
if re.search(r"F\\(800000000,", clock_table):
    raise SystemExit("Unexpected 800 MHz entry found; re-audit voltage/PLL limits before using this script")
if not re.search(r"rate_max\\[VDD_GX_HIGH_L1\\]\\s*=\\s*\\n?\\s*710000000", clk):
    raise SystemExit("SDM845-v2 GPU voltage ceiling is not verified at 710 MHz")

path = os.path.join(root, "arch/arm64/boot/dts/qcom/sdm845-gpu.dtsi")
s = open(path, encoding="utf-8").read()
first = re.search(r"(?ms)^\\t{3}qcom,gpu-pwrlevel@0\\s*\\{(.*?)^\\t{3}\\};", s)
if not first:
    raise SystemExit("Could not locate qcom,gpu-pwrlevel@0")
level = first.group(1)
checks = {
    "reg = <0>;": r"\\breg\\s*=\\s*<0>\\s*;",
    "RPMH_REGULATOR_LEVEL_TURBO_L1": r"qcom,level\\s*=\\s*<RPMH_REGULATOR_LEVEL_TURBO_L1>\\s*;",
    "bus-freq 12": r"qcom,bus-freq\\s*=\\s*<12>\\s*;",
    "bus-min 11": r"qcom,bus-min\\s*=\\s*<11>\\s*;",
    "bus-max 12": r"qcom,bus-max\\s*=\\s*<12>\\s*;",
}
for label, pattern in checks.items():
    if not re.search(pattern, level):
        raise SystemExit(f"Top GPU OPP safety precondition failed: {label}")
old_freq = re.search(r"qcom,gpu-freq\\s*=\\s*<(\\d+)>\\s*;", level)
if not old_freq or old_freq.group(1) not in ("600000000", "596000000", "710000000"):
    raise SystemExit("Unexpected top GPU OPP frequency; refusing to overwrite")

target = "596000000" if profile == "stock596" else "710000000"
new_level = level[:old_freq.start(1)] + target + level[old_freq.end(1):]
new_s = s[:first.start(1)] + new_level + s[first.end(1):]
if new_s == s:
    print(f"GPU profile already selected: {profile} ({target} Hz)")
else:
    open(path, "w", encoding="utf-8").write(new_s)
    print(f"Applied GPU profile {profile}: top KGSL OPP={target} Hz; no PLL/voltage table was expanded.")

out_dir = os.environ.get("RUNNER_TEMP", "/tmp")
with open(os.path.join(out_dir, "gpu-profile-audit.txt"), "w", encoding="utf-8") as f:
    f.write(f"profile={profile}\n")
    f.write(f"top_kgsl_opp_hz={target}\n")
    f.write("sdm845_v2_gpucc_rates=596000000,675000000,710000000\n")
    f.write("800000000=REJECTED (not in SDM845-v2 GPUCC clock table; voltage ceiling is 710000000)\n")
    f.write("touchscreen_sources=not modified\nbootanimation=not modified\n")
