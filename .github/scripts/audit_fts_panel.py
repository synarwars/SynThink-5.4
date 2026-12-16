#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Read-only audit of the Beryllium FTS panel source and build selection."""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
dts = root / "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi"
core = root / "drivers/input/touchscreen/focaltech_touch_mi/focaltech_core.c"
header = root / "drivers/input/touchscreen/focaltech_touch_mi/focaltech_core.h"
config = root / "out/.config"

for p in (dts, core, config):
    if not p.is_file():
        raise SystemExit("FTS audit missing required source/config: " + str(p))

dts_text = dts.read_text(errors="replace")
core_text = core.read_text(errors="replace")
header_text = header.read_text(errors="replace") if header.is_file() else ""
cfg = config.read_text(errors="replace")

def node_body(text, node):
    m = re.search(r"(?ms)^\s*" + re.escape(node) + r"\s*\{(.*?)^\s*\};", text)
    return m.group(1) if m else ""

node = node_body(dts_text, "focaltech@38")
compatible = re.findall(r'compatible\s*=\s*"([^"]+)"', node)
status = re.findall(r'status\s*=\s*"([^"]+)"', node)
reg = re.findall(r'reg\s*=\s*<([^>]+)>', node)
all_text = core_text + "\n" + header_text
ids = {}
for token in ("FT5452", "FT8719", "ft5452", "ft8719", "0x5452", "0x8719"):
    ids[token] = all_text.count(token)
firmware = sorted(set(re.findall(r'"([^"]+\.(?:bin|hex|fw))"', all_text, re.I)))
irq_lines = [x.strip() for x in node.splitlines() if re.search(r"irq|interrupt|reset|pinctrl|supply|regulator", x, re.I)]
id_lines = [x.strip() for x in all_text.splitlines() if re.search(r"FT5452|FT8719|0x5452|0x8719|chip.?id|vendor.?id", x, re.I)]
optional_avdd = 'regulator_get_optional(&data->client->dev, "avdd")' in core_text
report = [
    "SynThink Beryllium FTS source audit (read-only)",
    "DTS node focaltech@38 present: " + str(bool(node)),
    "DTS compatible: " + (", ".join(compatible) if compatible else "NOT FOUND"),
    "DTS status: " + (", ".join(status) if status else "implicit/default; inspect include chain"),
    "DTS reg: " + (", ".join(reg) if reg else "NOT FOUND"),
    "CONFIG_TOUCHSCREEN_FTS_MI=y: " + str("CONFIG_TOUCHSCREEN_FTS_MI=y" in cfg),
    "CONFIG_TOUCHSCREEN_NT36XXX_MI845 disabled: " + str("# CONFIG_TOUCHSCREEN_NT36XXX_MI845 is not set" in cfg),
    "Optional AVDD patch present: " + str(optional_avdd),
    "Controller token occurrence counts: " + repr(ids),
    "Firmware filename strings: " + (", ".join(firmware) if firmware else "none found in core/header"),
    "Relevant DTS electrical/IRQ lines:",
    *(irq_lines or ["  none matched"]),
    "Relevant controller ID source lines:",
    *(id_lines or ["  none matched"]),
    "Interpretation: source token matches are not proof that a chip ID is correctly probed or supported.",
    "Runtime proof required: FTS probe success, detected chip ID, firmware load result, input device registration, IRQ events and working getevent touch reports.",
]
out.write_text("\n".join(report) + "\n")
print(out.read_text())
