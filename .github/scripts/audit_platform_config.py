#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Audit Beryllium kernel config and source wiring for major hardware subsystems."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
out = Path(sys.argv[2])
cfg_path = root / "out/.config"
if not cfg_path.is_file():
    raise SystemExit("missing generated out/.config")

config = {}
for line in cfg_path.read_text(errors="replace").splitlines():
    if line.startswith("CONFIG_") and "=" in line:
        key, value = line.split("=", 1)
        config[key] = value
    elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
        config[line[2:].split(" is not set", 1)[0]] = "n"

groups = {
    "CPU and scheduler": {
        "CPU_FREQ": "y", "CPU_FREQ_GOV_SCHEDUTIL": "y",
        "CPU_FREQ_DEFAULT_GOV_SCHEDUTIL": "y",
        "SCHED_WALT": "y", "SCHED_HRTICK": "y", "PSI": "y",
        "CPU_INPUT_BOOST": "y",
    },
    "Memory and compression": {
        "SWAP": "y", "ZRAM": "y", "ZSMALLOC": "y", "MEMCG": "y", "MEMCG_SWAP": "y",
        "LZ4_COMPRESS": "y", "LZ4_DECOMPRESS": "y", "CRYPTO_LZ4": "y",
        "ZRAM_WRITEBACK": "n",
    },
    "Thermal and power policy": {
        "THERMAL": "y", "CPU_THERMAL": "y", "DEVFREQ_THERMAL": "y",
        "THERMAL_TSENS": "y", "QTI_THERMAL": "y",
        "QTI_THERMAL_LIMITS_DCVS": "y", "MSM_BCL_PERIPHERAL_CTL": "y",
    },
    "GPU and display": {
        "QCOM_KGSL": "y", "QCOM_KGSL_A630_LEGACY_SQE": "y",
        "DEVFREQ_GOV_QCOM_ADRENO_TZ": "y", "DEVFREQ_GOV_QCOM_GPUBW_MON": "y",
        "DRM": "y", "DRM_MIPI_DSI": "y", "DRM_PANEL": "y",
        "SDM_DISPCC_845": "y", "SDM_GPUCC_845": "y",
    },
    "USB and storage": {
        "USB": "y", "USB_DWC3": "y", "USB_DWC3_DUAL_ROLE": "y",
        "USB_DWC3_QCOM": "y", "USB_DWC3_MSM": "y", "TYPEC": "y",
        "QPNP_USB_PDPHY": "y", "EXTCON": "y", "EXTCON_QCOM_SPMI_MISC": "y",
        "USB_QCOM_EMU_PHY": "y", "SCSI_UFSHCD": "y",
        "SCSI_UFSHCD_QTI": "y", "SCSI_UFS_QCOM": "y",
        "MMC_SDHCI_MSM": "y",
    },
    "Charging and battery": {
        "POWER_SUPPLY": "y", "QCOM_POWER_SUPPLY": "y",
        "QPNP_FG_GEN3": "y", "QPNP_SMB2": "y",
        "SMB1355_SLAVE_CHARGER": "y", "REGULATOR_QPNP_LABIBB": "y",
    },
    "Camera media core": {
        "MEDIA_SUPPORT": "y", "MEDIA_CAMERA_SUPPORT": "y",
        "MEDIA_CONTROLLER": "y", "VIDEO_DEV": "y", "VIDEO_V4L2": "y",
    },
    "IOMMU and interconnect": {
        "ARM_SMMU": "y", "INTERCONNECT": "y",
        "INTERCONNECT_QCOM_SDM845": "y", "INTERCONNECT_QCOM_BCM_VOTER": "y",
    },
    "Root and modules": {
        "MODULES": "y", "MODULE_UNLOAD": "y", "SECURITY_SELINUX": "y",
        "KSU": "y", "KSU_MANUAL_HOOK": "y", "KSU_MULTI_MANAGER_SUPPORT": "y",
        "KSU_MANUAL_HOOK_AUTO_SETUID_HOOK": "y",
        "KSU_MANUAL_HOOK_AUTO_INITRC_HOOK": "y",
        "KSU_MANUAL_HOOK_AUTO_INPUT_HOOK": "y",
    },
    "Android core and filesystems": {
        "ANDROID": "y", "ANDROID_BINDER_IPC": "y", "ANDROID_BINDERFS": "y",
        "ASHMEM": "y", "ION": "y", "ION_MSM_HEAPS": "y",
        "EXT4_FS": "y", "F2FS_FS": "y", "FUSE_FS": "y",
        "OVERLAY_FS": "y", "TMPFS": "y", "EROFS_FS": "y",
        "FS_ENCRYPTION": "y", "DM_VERITY": "y", "DM_CRYPT": "y",
        "CGROUPS": "y", "CGROUP_BPF": "y", "PREEMPTION": "y",
    },
}
lines = [
    "SynThink 5.4.302 — Beryllium platform config audit",
    "Config source: out/.config after olddefconfig",
    "Scheduler note: WALT is audited as CONFIG_SCHED_WALT; this source does not expose a separate CPU_FREQ_GOV_WALT governor.",
    "CPU input boost note: SynThink bounded 120 ms QoS boost is enabled for the isolated latency experiment; governor and thermal ceilings remain unchanged.",
]
failures = []
for group, expected in groups.items():
    lines.append("")
    lines.append("[" + group + "]")
    for symbol, want in expected.items():
        got = config.get("CONFIG_" + symbol, "n" if want == "n" else "unset")
        ok = got == want
        status = "PASS" if ok else "CHECK"
        lines.append(f"{status}: CONFIG_{symbol}={got} (expected {want})")
        if not ok and group != "Camera media core":
            failures.append(f"CONFIG_{symbol}={got}, expected {want}")

beryllium = root / "arch/arm64/boot/dts/xiaomi/beryllium"
p0 = beryllium / "beryllium-p0.dtsi"
camera_dts = beryllium / "beryllium-p0-camera-sensor-mtp.dtsi"
p0_text = p0.read_text(errors="replace") if p0.is_file() else ""
cam_text = camera_dts.read_text(errors="replace") if camera_dts.is_file() else ""
lines += [
    "",
    "[Beryllium DTS wiring]",
    "Camera sensor DTS file present: " + str(camera_dts.is_file()),
    "Camera DTS included by p0: " + str("beryllium-p0-camera-sensor-mtp.dtsi" in p0_text),
    "Camera flash nodes: " + str(cam_text.count("compatible = \"qcom,camera-flash\"")),
    "PMI8998 charger node referenced: " + str("&pmi8998_charger" in p0_text),
    "PMI8998 fuel-gauge node referenced: " + str("&pmi8998_fg" in p0_text),
    "SMB1355 charger nodes referenced: " + str("&smb1355_charger_0" in p0_text and "&smb1355_charger_1" in p0_text),
    "Stock Tianma DSI panel remains default: " + str('qcom,dsi-default-panel = <&dsi_tianma_fhd_nt36672a_video>;' in p0_text),
    "FT8719 EBBG display panel DTS reference present: " + str("&dsi_ebbg_fhd_ft8719_video" in p0_text),
]
camera_paths = [
    "techpack/camera",
    "drivers/media/platform/msm/camera_v2",
    "drivers/media/platform/qcom",
    "drivers/media/platform/msm",
]
found = [p for p in camera_paths if (root / p).is_dir()]
lines.append("Camera driver source directories found: " + (", ".join(found) if found else "none in checked locations"))
lines.append("Camera note: media/V4L2 config and DTS are not proof that the vendor camera stack is built or loaded; verify vendor modules and sensor probe/capture on-device.")
lines.append("ZRAM note: ZRAM and LZ4 support are compiled, but active ZRAM algorithm/ratio are runtime properties and must be checked on-device.")
lines.append("Thermal note: keep all TSENS/QTI/CPU/GPU thermal paths enabled; do not bypass safety throttling.")
if failures:
    lines.append("")
    lines.append("CONFIGURATION FAILURES:")
    lines.extend(failures)
else:
    lines.append("")
    lines.append("All required non-camera platform config assertions passed.")
out.write_text("\n".join(lines) + "\n")
print(out.read_text())
if failures:
    raise SystemExit(1)
