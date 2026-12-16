# SynThink 5.4 — audit and work tracker

Last audited: 2026-12-16 (UTC+7)
Repository: https://github.com/synarwars/SynThink-5.4
Target device represented by the current build pipeline: Xiaomi POCO F1 (Beryllium), Snapdragon 845.
Current kernel source package: `source-5.4.302` release asset, SHA-256
`38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`.
Kernel release emitted by CI: `5.4.302-SynThink`.

## Critical target clarification

The requested ROM baseline is Linux 4.9, while the currently selected kernel source and CI output are Linux 5.4.302. The `boot-4.9-gua.img` release asset is a boot-image reference, not proof that the produced kernel is Linux 4.9. A 5.4 kernel may be usable with a ROM whose original kernel was 4.9 only if the device/vendor interface, DTB, firmware, modules, SELinux policy, and userspace expectations are compatible. This must be demonstrated on the actual device. Do not label the 5.4.302 output as a 4.9 kernel or claim successful 4.9-ROM boot based only on compiling it.

## Confirmed by CI/source assertions

| Area | Current evidence | Status |
|---|---|---|
| Kernel source | Source release archive downloads, validates and contains Beryllium kernel Makefile + Hydra defconfig | Confirmed |
| Build target | arm64 / SDM845 / Beryllium; reported release 5.4.302-SynThink | Confirmed |
| Toolchain | Neutron Clang 23.0.0git archive checksum and tool identity checked | Confirmed |
| Kernel + DTBs | NVT and FTS matrix jobs both compiled kernel and five Beryllium DTBs successfully in run 49600013507 | Compile passed |
| NVT / FTS selection | CI explicitly enables one touchscreen controller at a time because the two DTS nodes share physical IRQ/reset GPIO resources | Build variants are isolated; not simultaneous |
| NVT wake lifecycle | OF compatible alias, IRQ-wake enable tracking and resume release are source-asserted | Source checks passed; device test pending |
| FTS path | Optional AVDD handling patch and FTS-specific build path applied | Build stage passed; device test pending |
| DT2W panel-hold | Akedore-derived NVT/FTS suspend/resume sequence patch step passed in CI | Source step passed; gesture test pending |
| Panel ESD | Existing panel ESD IRQ recovery restore step passed | Source step passed; stress test pending |
| LZ4 1.11.1 | Workflow upgrade step and upstream round-trip tests passed | CI checks passed; boot/runtime test pending |
| BakaSU | Pinned BakaSU source and Linux 5.4 manual-hook integration/configuration steps passed | Compile/config checks passed; manager/root runtime test pending |
| NTSYNC | Built as ARM64 module and module packaging step reached | Compile passed; runtime test pending |
| CPU input boost / WALT | Integration steps and scheduler source capture passed | Compile passed; performance/thermal tuning pending |

## Current known CI failure

Run `49600013507` (branch `fix/hydra-stock-display-baseline`, commit `b353d8f`) compiled both NVT and FTS kernel/DTB jobs, but both failed during AnyKernel3 ZIP validation. The archive already contained `Image.gz-dtb`; the validator used an over-escaped printf newline format, causing the complete entry list to be compared as one line. This was a packaging-check defect, not a kernel compilation failure.

Correction committed to `fix/hydra-stock-display-baseline`:
- Commit: `b13acb2bfba06f4166d4494651bc38e3c5e12a2a`
- Change: correct the printf newline in AnyKernel ZIP entry validation.
- Validation rerun: [GitHub Actions run 49801762133](https://github.com/synarwars/SynThink-5.4/actions/runs/49801762133) is running both NVT and FTS jobs after the correction; packaging result is not yet known.
- Integration PR: [#1](https://github.com/synarwars/SynThink-5.4/pull/1) is open as a draft against `main`; it is intentionally not merged while CI is pending.
- A successful workflow still does not prove device boot.

## Required work — not yet certified

### Boot and Linux 4.9 ROM compatibility
- Identify exact ROM build, vendor image, firmware, boot header version, DTB selection and module set for the target device.
- Compare kernel config, boot image header, cmdline, ramdisk/fstab, DTB and vendor module ABI against the working 4.9 ROM baseline.
- Check vermagic, symbol CRCs, module dependencies and load order for every required vendor module.
- Test cold boot, warm reboot, recovery flashing, encryption/data mount, SELinux enforcing, suspend/resume, shutdown and hard reboot on-device.
- Keep a known-good boot image and recovery path available. No flashable build should be called safe until this passes.

### Touchscreen and display
- Preserve the existing fixed NVT and FTS driver implementations; no blind replacement or cross-panel merge.
- Verify correct panel/controller identification, IRQ/reset GPIO ownership, regulators, pinctrl, I2C address and DTS match for each physical variant.
- Test DT2W/DT2S independently on NVT and FTS, including repeated suspend/resume, deep sleep, charger connected, ESD recovery and gesture disable.
- Confirm stock display panel timing, brightness, backlight, refresh, color, DSI lane/PHY, panel ESD and resume.
- Confirm the selected DTB matches the actual panel revision. Do not enable both shared-GPIO touch controllers together.

### Hardware and power
- Audit CPU OPP tables, cpufreq policies, scheduler/WALT, input boost, thermal cooling maps and thermal trip points together; do not disable safety thermal controls.
- Audit Adreno 630 KGSL, firmware/ZAP, devfreq, SMMU, interconnect and GPU power levels.
- Audit camera sensor/EEPROM/CCI/ISP and camera provider dependencies.
- Audit USB role/Type-C/OTG, USB gadget, MTP/PTP, ADB, charging, battery/charger IC, fuel gauge and suspend charging.
- Audit memory reclaim, LMK/LMKD contract, zRAM, swap, CMA, ION/ DMA heaps, PSI and OOM behaviour.
- Audit Wi-Fi, Bluetooth, audio, sensors, NFC (if present), storage/UFS, modem and other device-specific drivers.
- Run stress, thermal soak, memory pressure, camera/USB transfer and repeated reboot tests; inspect dmesg, ramoops/pstore and bugreports.

### Root and module compatibility
- BakaSU integration is currently built against a pinned source commit with Linux 5.4 manual hooks. Verify the exact manager release/API expected by the user, hook correctness, SELinux, policy, module loading and root persistence on-device.
- Magisk is primarily userspace/boot-patching integration; `NO_MAGISK_CHECK=1` in AnyKernel3 only disables the installer's Magisk check. It does not itself prove Magisk root compatibility.
- Test BakaSU and Magisk separately, including installation/update/uninstall and module service execution. Avoid simultaneous root frameworks unless explicitly supported.
- Resukisu compatibility must be tested against its supported kernel/root interface; do not assume it is interchangeable with BakaSU.

### LZ4 and FTS upgrades
- LZ4 1.11.1 source replacement and round-trip checks passed in CI. Still verify kernel in-tree API compatibility, compressor/decompressor paths, initramfs/module compression and boot-time decompression.
- FTS FT5452/FT8719 upgrade is not yet evidenced as completed. First identify the exact controller IDs, firmware format, DTS bindings, regulators and existing fixed driver baseline. Add explicit ID support without changing NVT or the known-good FTS paths; compile and test each panel separately.

## Deferred by request
- Do not publish or package `Image.gz` / `Image.gz-dtb` as a final user-facing release until the user requests that stage. CI may compile intermediate kernel artifacts for validation, but no boot success claim is made.

## Rule for status updates
Every material change should update this file and the CI artifacts. Record commit SHA, workflow run, exact job result, source archive SHA-256, and whether evidence is source-only, compile-only, or on-device. Never mark hardware behaviour as verified from source assertions or CI compilation alone.
