#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Read-only audit of Beryllium FTS controller detection and firmware wiring."""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
base = root / "drivers/input/touchscreen/focaltech_touch_mi"
dts = root / "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi"
paths = {
    "config": base / "focaltech_config.h",
    "common": base / "focaltech_common.h",
    "core": base / "focaltech_core.c",
    "flash": base / "focaltech_flash.c",
    "ft5452": base / "focaltech_upgrade_ft5452.c",
    "ft8719": base / "focaltech_upgrade_ft8719.c",
    "kconfig": base / "Kconfig",
    "makefile": base / "Makefile",
    "build_config": root / "out/.config",
}
for p in (dts, *paths.values()):
    if not p.is_file():
        raise SystemExit("FTS audit missing required source/config: " + str(p))

text = {k: p.read_text(errors="replace") for k, p in paths.items()}
dts_text = dts.read_text(errors="replace")

def node_body(source, node):
    m = re.search(r"(?ms)^\\s*" + re.escape(node) + r"\\s*\\{(.*?)^\\s*\\};", source)
    return m.group(1) if m else ""

node = node_body(dts_text, "focaltech@38")
mapping = text["common"]
config = text["config"]
flash = text["flash"]
core = text["core"]
build_cfg = text["build_config"]

def section(name, source, pattern):
    m = re.search(pattern, source, re.S)
    return m.group(1) if m else ""

fw_names = re.findall(r'#define\\s+(FTS_UPGRADE_FW\\w*)\\s+"([^"]+)"', config)
fw_records = []
for macro, rel in fw_names:
    fp = base / rel
    fw_records.append(f"{macro}: {rel} ({fp.stat().st_size} bytes)" if fp.is_file()
                      else f"{macro}: {rel} (MISSING)")
chip_mapping = section("mapping", mapping, r"#define\\s+FTS_CHIP_TYPE_MAPPING\\s*\\{(.*?)\\n\\}")
ft5452_func = section("ft5452_func", text["ft5452"], r"struct\\s+upgrade_func\\s+upgrade_func_ft5452\\s*=\\s*\\{(.*?)\\};")
ft8719_func = section("ft8719_func", text["ft8719"], r"struct\\s+upgrade_func\\s+upgrade_func_ft8719\\s*=\\s*\\{(.*?)\\};")
func_list = section("func_list", flash, r"struct\\s+upgrade_func\\s*\\*upgrade_func_list\\[\\]\\s*=\\s*\\{(.*?)\\};")
fw_list = section("fw_list", flash, r"struct\\s+upgrade_fw\\s+fw_list\\[\\]\\s*=\\s*\\{(.*?)\\};")
chip_cfg = re.search(r"^\\s*#define\\s+FTS_CHIP_TYPE\\s+(.+)$", config, re.M)
node_lines = [x.strip() for x in node.splitlines() if re.search(r"irq|interrupt|reset|pinctrl|supply|regulator", x, re.I)]
compatible = re.findall(r'compatible\\s*=\\s*"([^"]+)"', node)
reg = re.findall(r"reg\\s*=\\s*<([^>]+)>", node)
status = re.findall(r'status\\s*=\\s*"([^"]+)"', node)
report = [
    "SynThink Beryllium FTS controller/firmware audit (read-only)",
    f"DTS focaltech@38 present: {bool(node)}",
    "DTS compatible: " + (", ".join(compatible) if compatible else "NOT FOUND"),
    "DTS status: " + (", ".join(status) if status else "implicit/default"),
    "DTS reg: " + (", ".join(reg) if reg else "NOT FOUND"),
    f"CONFIG_TOUCHSCREEN_FTS_MI=y: {'CONFIG_TOUCHSCREEN_FTS_MI=y' in build_cfg}",
    f"CONFIG_TOUCHSCREEN_NT36XXX_MI845 disabled: {'# CONFIG_TOUCHSCREEN_NT36XXX_MI845 is not set' in build_cfg}",
    "FTS_CHIP_TYPE: " + (chip_cfg.group(1).strip() if chip_cfg else "NOT FOUND"),
    "Runtime ID map rows (high-byte / low-byte):",
    chip_mapping.strip() or "NOT FOUND",
    "FT5452 updater present: " + str(bool(ft5452_func)),
    "FT5452 updater registration: " + str("&upgrade_func_ft5452" in func_list),
    "FT5452 updater ctype: " + (re.search(r"\\.ctype\\s*=\\s*\\{([^}]+)", ft5452_func).group(1) if re.search(r"\\.ctype\\s*=\\s*\\{([^}]+)", ft5452_func) else "NOT FOUND"),
    "FT8719 updater present: " + str(bool(ft8719_func)),
    "FT8719 updater registration: " + str("&upgrade_func_ft8719" in func_list),
    "FT8719 updater ctype: " + (re.search(r"\\.ctype\\s*=\\s*\\{([^}]+)", ft8719_func).group(1) if re.search(r"\\.ctype\\s*=\\s*\\{([^}]+)", ft8719_func) else "NOT FOUND"),
    "Firmware payloads:",
    *(fw_records or ["none declared"]),
    "Firmware list uses fw_file/fw_file2: " + str("fw_file" in fw_list and "fw_file2" in fw_list),
    "FTS auto-upgrade enabled: " + str("#define FTS_AUTO_UPGRADE_EN                     1" in config),
    "FTS gesture enabled in build config: " + str("CONFIG_TOUCHSCREEN_FTS_MI=y" in build_cfg and "#define FTS_GESTURE_EN                          1" in config),
    "DTS electrical/IRQ lines:",
    *(node_lines or ["none matched"]),
    "Interpretation: updater presence/registration is source evidence only. Firmware-to-controller matching and flashing safety require confirming actual detected chip ID and panel-specific firmware provenance.",
    "Runtime proof required: successful I2C probe, detected ID, selected updater and firmware version, input registration, IRQ events, touch reports, suspend/resume and DT2W/DT2S tests.",
]
out.write_text("\\n".join(report) + "\\n")
print(out.read_text())
