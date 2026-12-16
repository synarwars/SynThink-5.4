#!/usr/bin/env python3
"""Read-only audit of Beryllium NVT driver/DT bindings and gesture lifecycle."""
import pathlib
import re
import sys

if len(sys.argv) != 3:
    raise SystemExit("usage: audit_nvt_panel.py KERNEL_ROOT REPORT")
root = pathlib.Path(sys.argv[1])
report = pathlib.Path(sys.argv[2])
driver = root / "drivers/input/touchscreen/nt36xxx_los/nt36xxx.c"
dts = root / "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi"
if not driver.is_file() or not dts.is_file():
    raise SystemExit("required NVT driver or Beryllium DTS is missing")
src, dt = driver.read_text(errors="replace"), dts.read_text(errors="replace")
matches = re.findall(r'\.compatible\s*=\s*"([^"]+)"', src[src.find("nvt_match_table"):src.find("};", src.find("nvt_match_table"))])
dt_compat = re.findall(r'compatible\s*=\s*"([^"]+)"', dt[dt.find("novatek@62"):dt.find("};", dt.find("novatek@62"))])
checks = {
    "driver OF compatible table present": bool(matches),
    "DTS NVT node declares compatible": bool(dt_compat),
    "driver/DTS compatible intersection": bool(set(matches) & set(dt_compat)),
    "gesture compile-time path": "WAKEUP_GESTURE" in src,
    "gesture enable control": "gesture_enabled" in src or "wakeup_gesture" in src.lower(),
    "IRQ wake enable path": "enable_irq_wake" in src,
    "IRQ wake disable path": "disable_irq_wake" in src,
    "suspend callback": "nvt_ts_suspend" in src,
    "resume callback": "nvt_ts_resume" in src,
    "input registration": "input_register_device" in src or "input_register_device" in src,
}
lines = [
    "READ-ONLY NVT SOURCE AUDIT — no driver/DTS files modified by this script",
    "Driver compatible(s): " + (", ".join(matches) if matches else "NOT FOUND"),
    "DTS compatible(s): " + (", ".join(dt_compat) if dt_compat else "NOT FOUND"),
]
lines.extend(f"{'PASS' if ok else 'REVIEW'}: {name}" for name, ok in checks.items())
lines.append("This is static source evidence only; probe, input registration, DT2W/DT2S and suspend/wake require device logs and physical testing.")
report.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
