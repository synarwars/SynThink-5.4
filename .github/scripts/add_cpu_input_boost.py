#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Install SynThink's bounded input-triggered CPUFreq QoS boost into Linux 5.4."""
import os
import sys

root, driver_src = sys.argv[1:3]
kconfig = os.path.join(root, "drivers/cpufreq/Kconfig")
makefile = os.path.join(root, "drivers/cpufreq/Makefile")
driver_dst = os.path.join(root, "drivers/cpufreq/cpu_input_boost.c")

for path in (kconfig, makefile, driver_src):
    if not os.path.isfile(path):
        raise SystemExit("CPU Input Boost integration: missing " + path)

k = open(kconfig, encoding="utf-8").read()
m = open(makefile, encoding="utf-8").read()
if "config CPU_INPUT_BOOST" in k or "CONFIG_CPU_INPUT_BOOST" in m or os.path.exists(driver_dst):
    raise SystemExit("CPU Input Boost already exists in source; refusing duplicate integration")

anchor = "if CPU_FREQ\n"
if k.count(anchor) != 1:
    raise SystemExit("CPU Input Boost: expected one 'if CPU_FREQ' Kconfig anchor")
entry = """if CPU_FREQ

config CPU_INPUT_BOOST
	bool "SynThink CPU input boost"
	depends on INPUT && SMP
	default n
	help
	  Optional short-lived CPUFreq minimum-frequency QoS vote on input.
	  Disabled by default until device profiling validates thermal, hotplug
	  and latency behaviour. The active governor and thermal limits remain in control.

"""
k = k.replace(anchor, entry, 1)
m += "\n# SynThink bounded input-triggered CPUFreq QoS boost\nobj-$(CONFIG_CPU_INPUT_BOOST) += cpu_input_boost.o\n"
with open(kconfig, "w", encoding="utf-8") as f:
    f.write(k)
with open(makefile, "w", encoding="utf-8") as f:
    f.write(m)
with open(driver_dst, "w", encoding="utf-8") as dst, open(driver_src, encoding="utf-8") as src:
    dst.write(src.read())

# Fail early on accidental source drift or missing safety properties.
c = open(driver_dst, encoding="utf-8").read()
required = (
    "freq_qos_add_request", "freq_qos_update_request",
    "freq_qos_remove_request", "INPUT_BOOST_DURATION_MS 120",
    "INPUT_BOOST_DEBOUNCE_MS 30", "input_register_handler",
    "input_unregister_handler", "policy->cpuinfo.max_freq",
    "ABS_MT_POSITION_X", "ABS_X", "dev->absbit", "has_keys",
)
for token in required:
    if token not in c:
        raise SystemExit("CPU Input Boost source assertion failed: " + token)
if "policy->governor" in c or "CPUFREQ_GOV_" in c:
    raise SystemExit("CPU Input Boost must not modify governor selection")
if "\tdefault n" not in k:
    raise SystemExit("CPU Input Boost must remain opt-in pending device-side profiling")
print("CPU Input Boost integrated as opt-in only: 120ms QoS floor, 30ms debounce; disabled by default pending thermal/hotplug/latency validation.")
