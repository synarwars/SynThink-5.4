# SynThink 5.4 — audit and work tracker

Last audited: 2026-12-16 (UTC+7)
Repository: https://github.com/synarwars/SynThink-5.4
Target device represented by the current build pipeline: Xiaomi POCO F1 (Beryllium), Snapdragon 845.
Current kernel source package: `source-5.4.302` release asset, SHA-256
`38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`.
Kernel release emitted by CI: `5.4.302-SynThink`.

## Boot baseline — user-confirmed

The user confirms that the current SynThink kernel has already booted successfully on the target ROM based on Linux 4.9. Treat this as an established device-tested baseline and do not restart the project with a generic 4.9 compatibility investigation. Preserve the working boot path while fixing FTS touch responsiveness and stuttering. Record the user's boot confirmation as device evidence; future changes still require regression testing to ensure they do not break that known-good boot. The kernel source/build release remains Linux 5.4.302-SynThink; this is distinct from the ROM's original Linux 4.9 baseline.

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
- User confirms the existing kernel has already booted on the Linux 4.9-based ROM; the remaining issue is post-boot functionality, especially FTS touch and stuttering. The rerun is still a compile/package validation, not a runtime touch/performance test.

## Required work — not yet certified

### Boot regression protection
- Preserve the already working Linux 4.9-ROM boot path and the known-good recovery route.
- For every meaningful driver, DTS, scheduler, memory, display or power change, run a boot regression and check cold boot, warm reboot, encryption/data mount, SELinux, suspend/resume and shutdown.
- Compare vendor module loading and dmesg against the known-good baseline only when a regression indicates an ABI or dependency issue. Do not treat this as an unresolved boot-from-zero task.

### FTS touch — highest priority
- FTS build currently selects `focaltech@38` and disables `novatek@62` because the two controllers share Beryllium IRQ/reset GPIO resources. Keep this one-controller-per-build rule.
- Current FTS-only patch changes AVDD acquisition to optional and guards regulator enable/disable/release. This alone does not prove the controller probes or registers an input device.
- Investigate why the FTS panel does not register/respond to touch: verify actual controller ID (including FT5452/FT8719), I2C address 0x38, compatible string, driver Kconfig/Makefile selection, probe path, firmware loading, IRQ polarity/trigger, reset timing, pinctrl, regulators (vddio/vsp/vsn/avdd), input capabilities and event reporting.
- Capture FTS-only boot logs: `dmesg | grep -iE 'focal|fts|touch|i2c|regulator|irq|firmware'`, `/proc/bus/input/devices`, `getevent -pl`, and the relevant DTS node. Identify first probe error before changing code.
- Preserve the already-fixed FTS and NVT code paths; make narrow fixes only after evidence identifies the failing stage.
- Validate normal touch, multitouch, edge/corner response, charging, repeated suspend/resume, DT2W/DT2S and ESD recovery on the physical FTS panel.

### NVT and display regression protection
- Preserve the known-good NVT implementation and its wake lifecycle; no blind replacement.
- Test DT2W/DT2S independently on NVT and FTS, including repeated suspend/resume, deep sleep, charger connected, ESD recovery and gesture disable.
- Confirm stock display panel timing, brightness, backlight, refresh, color, DSI lane/PHY, panel ESD and resume.
- Confirm selected DTB matches actual panel revision; do not enable both shared-GPIO touch controllers together.

### Stuttering and performance — highest priority
- Profile the stutter before tuning: collect `dmesg`, scheduler traces, CPUFreq transitions, PSI/memory pressure, LMK/LMKD events, GPU KGSL/devfreq frequencies, thermal throttling and storage I/O latency during repeatable scroll/app-launch/game workloads.
- Audit the added 120 ms CPU input-boost QoS driver for policy lifetime, CPU hotplug, suspend/resume, workqueue cancellation, repeated policy references and thermal-cap interaction. It must not leak `cpufreq_cpu_get()` references or retain stale policy pointers.
- Audit WALT governor integration against the target tree's scheduler APIs and default governor configuration. Keep it optional; do not switch the default governor until comparative latency, battery and thermal measurements justify it.
- Check schedutil/IOWait boost, migration, uclamp, CPU capacity/OPP tables, GPU devfreq and memory reclaim as one system. Avoid stacking boosts that create heat followed by thermal throttling, which can worsen stutter.
- Run repeatable frame-time/latency tests under cool and heat-soaked conditions, plus background memory pressure; record before/after results.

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


## Latest work after user clarification

- Boot on the Linux 4.9-based ROM is treated as user-confirmed and established. Do not reopen generic boot compatibility as the primary task; preserve boot as a regression gate.
- Main defects: FTS panel touch does not respond and system stutters.
- Source review found the earlier supplied log labeled as FTS actually enumerated NVT PID 5907 / NVTCapacitiveTouchScreen. That log cannot validate FTS; FTS-specific runtime probe/input logs are required.
- The existing FTS build selects `focaltech@38`, disables `novatek@62`, and requires `CONFIG_TOUCHSCREEN_FTS_MI=y`. It also applies optional-AVDD handling. These are build-time facts only.
- Added read-only source audit `.github/scripts/audit_fts_panel.py` and an FTS-only CI step to report controller ID tokens (FT5452/FT8719), DTS compatible/status/regulators/IRQ/reset hints, firmware filename strings, and final config. The report explicitly distinguishes source tokens from actual runtime support.
- Added audit output collection for `fts-panel-source-audit.txt` and performance symbol audit. This should identify whether FT5452/FT8719 support is absent or merely unverified before any driver edits.
- Stuttering work is now profiling-first. Audit the added CPU input boost policy lifetime/hotplug behaviour, WALT/schedutil interaction, GPU devfreq, memory pressure and thermal throttling before tuning. Do not stack aggressive boosts or weaken thermal protection.

- FTS audit CI first failed because the workflow has no repository checkout, so invoking `.github/scripts/audit_fts_panel.py` by workspace-relative path was invalid. Corrected the step to download the script from the pinned branch URL into `$RUNNER_TEMP` before running it (commit `f3b28f1`). This was a diagnostic-step path error, not an FTS driver compile failure.
- Next validation run must confirm the audit report is generated and retained as a build artifact; then inspect the FT5452/FT8719 findings before touching driver implementation.

- After correcting the runner script path, workflow run `49803294879` is rebuilding both FTS and NVT variants from commit `f3b28f1`; run `49803285139` is the audit job. At the latest check both build jobs were still running, so no final result is claimed.
- The FTS source-audit step is designed to capture whether FT5452/FT8719 identifiers and firmware strings exist in the actual source archive, alongside the enabled FTS config and DTS details. Review its artifact before changing the fixed driver.


## 2026-12-16 follow-up: FTS audit ordering and controller coverage

- The FTS build's source-audit step was placed before the defconfig/configuration step, so CI correctly failed because `out/.config` did not exist yet. This is a workflow-order defect, not a compiler or touchscreen-driver failure.
- Fixed on `fix/hydra-stock-display-baseline` in commit `377d0ffd6e4fa89f1e3ccdca0ddcae3b1b3b5163`: the FTS audit now runs after kernel configuration. A fresh build is triggered by the push.
- Independent source audit confirms the tree contains both `focaltech_upgrade_ft5452.c` and `focaltech_upgrade_ft8719.c`, and both upgrade handlers are registered in `focaltech_flash.c`. The FTS configuration currently hard-selects `FTS_CHIP_TYPE _FT8719`; verify actual controller identification/firmware selection against the physical panel before changing this. Do not force FT5452 as the global chip type.
- FTS gesture implementation is compiled behind `FTS_GESTURE_EN=1`, with suspend/resume handlers present. This proves source support only; actual double-tap wake still requires runtime input/sysfs and suspend/resume testing.
- FTS DTS node is `focaltech@38`, I2C address `0x38`, IRQ GPIO 31, reset GPIO 32, vddio via PM8998 L14, LAB/IBB supplies, and active/suspend pinctrl states. AVDD is commented out in the base DTS; optional-AVDD handling remains narrowly scoped.
- The NVT path remains isolated and unchanged by the FTS-only changes. Do not combine FTS and NVT because they share IRQ/reset resources.
- Prior FTS build run `49803294879` failed only because the audit ran before `out/.config` was generated. NVT build in that run progressed through source integrations and was compiling; re-check the new run before any release.
- LZ4 v1.11.1 round-trip checks, NTSYNC build self-test preparation, BakaSU manual-hook integration, and scheduler/performance source integrations passed their CI steps in the NVT job before compilation. These are not yet evidence of on-device behavior or final release readiness.


## Latest CI state — 2026-12-16 20:xx WIB

- Workflow run `49804417324` (audit) passed for commit `377d0ffd6e4fa89f1e3ccdca0ddcae3b1b3b5163`.
- Workflow run `49804417301` is running both `build (NVT)` and `build (FTS)`. Both have completed dependency/source preparation and are in the Hydra defconfig/configuration stage; the FTS source audit is now correctly ordered after configuration. Kernel compile, packaging and artifact upload have not yet completed.
- FTS source tree contains FT5452 and FT8719 upgrade handler files and registers both handlers. The global chip selection remains FT8719, so a second controller's actual probe/firmware selection must be validated, not assumed.
- Do not mark the build successful until both variants compile and AnyKernel archives pass validation. Do not publish Image.gz.


## 2026-12-16 — verified NVT/FTS CI outputs and deeper FTS audit

- Run `49804417301` completed successfully: both `build (NVT)` and `build (FTS)` jobs succeeded, including kernel build, five Beryllium DTBs, AnyKernel3 packaging and artifact upload. Audit run `49804417324` also succeeded.
- CI artifacts created for internal validation:
  - NVT flashable ZIP artifact ID `17004691035`, SHA-256 of inner AnyKernel ZIP: `50451e909c09f3b374382a1a176027e9a07506613c75f3863724aad30510060d`.
  - FTS flashable ZIP artifact ID `17004995834`, SHA-256 of inner AnyKernel ZIP: `1705e5a714d0073acda2efafc00e0d65fd3b9fb16abd24ed5a65c151791fff70`.
  - Both ZIPs contain `Image.gz-dtb`, AnyKernel3 installer, device check for `beryllium`, and preserve the existing ramdisk. The installer sets `NO_MAGISK_CHECK=1`; this only skips the installer Magisk check and is not proof of Magisk runtime compatibility.
  - Build reports explicitly state device-side flashing and successful boot are unverified. These are CI artifacts, not a public final release; user requested Image.gz delivery later.
- BakaSU source pinned at `ee6f4c6d95aceb355856382e933b796e32df47d1`, built into the kernel with Linux 5.4 manual hooks. This is compile evidence only; BakaSU manager/root/SELinux/module persistence need on-device tests. Magisk and Resukisu also need separate runtime tests.
- LZ4 v1.11.1 is pinned to upstream commit `aa4647fad575d01a874aaaadcdbe8e6a40e072f5`; userspace block round-trip test passed 36 cases. Kernel ZRAM compression/decompression and boot-time paths remain unverified.
- NTSYNC builds as ARM64 module and an ARM64 self-test executable is produced; the test has not yet been run on the phone.
- DT2W source audit reports NVT and FTS panel-hold hooks, suspend/resume pairing, and gesture accessor present. Device gesture behaviour is still unverified.
- FTS audit report initially counted zero literal strings because it only scanned core/header files, not config, ID map, upgrade implementations, or firmware payload declarations. This was an audit-script blind spot, not evidence that the handlers were absent. Source archive inspection confirms:
  - `focaltech_upgrade_ft5452.c` and `focaltech_upgrade_ft8719.c` exist.
  - `focaltech_flash.c` registers both `upgrade_func_ft8719` and `upgrade_func_ft5452`.
  - Their updater `ctype` values are `0x0D` and `0x81` respectively; `focaltech_common.h` contains the controller ID byte mapping.
  - `focaltech_config.h` selects `FTS_CHIP_TYPE _FT8719`, enables gesture and auto-upgrade, and declares firmware blobs `fw_ft8719_e10.i` and `fw_ft3518_e5.i`. The second blob is named FT3518, not FT5452; do not assume it is the correct FT5452 image. Confirm project/vendor mapping and physical chip ID before allowing any firmware update.
- The FTS source-audit script has been expanded to inspect the runtime ID map, both updater registrations and ctype values, firmware file presence/size, build config, DTS and gesture/auto-upgrade switches. Commits `e3f878d` and `d6f799b` update/fix the script; validation is running in Actions runs `49809245857` and `49809273942`.
- Performance config currently reports `CONFIG_CPU_FREQ_DEFAULT_GOV_PERFORMANCE=y`, WALT, schedutil, PSI, ZRAM, swap, KGSL and thermal enabled. Do not change the default governor or stack extra boosts without on-device latency, frequency, thermal and battery measurements; performance governor may contribute to heat/thermal cycling depending on policy and device configuration.
- No on-device boot, FTS touch, NVT/FTS DT2W/DT2S, Magisk/BakaSU/Resukisu, camera, USB, charging, memory-pressure or thermal-soak test has been performed by CI. Preserve the user-confirmed Linux 4.9-ROM boot baseline and require regression confirmation after installation.


## Compile-log review — warnings that need follow-up

The successful NVT and FTS build logs were reviewed beyond the Actions green status:

- Both variants report five pre-existing C/Clang style warnings in filesystem code, an unused DSI label, and a static EXPORT_SYMBOL modpost warning. They do not stop the build; assess only if runtime symptoms point to those paths.
- BakaSU prints `ksu_handle_post_execve hook not found` from its compatibility layer. The mandatory manual-hook checker separately reports `ksu_handle_execveat`, `ksu_handle_faccessat`, `ksu_handle_stat`, `ksu_handle_newfstat_ret`, `ksu_handle_fstat64_ret`, and `ksu_handle_sys_reboot` found. The post-execve message is not by itself proof of a missing required hook; confirm the pinned BakaSU 5.4 no-post-execve compatibility path and test root escalation on device.
- LZ4 1.11.1 emits stack-frame warnings of 16,496 bytes for legacy convenience compressor APIs, and deprecation warnings for `LZ4_decompress_fast*` calls in the kernel wrapper. Build still passes, but these need call-site and kernel-stack review before claiming the LZ4 integration is fully audited. Do not silence warnings or change API semantics blindly. Determine whether the large-stack convenience functions are called by any kernel path; if so, migrate to caller-provided extState/heap-safe use. Check the exact decompressor contract and compressed-size availability before replacing deprecated APIs with safe variants.
- The compile logs are warnings-only; no compiler errors or undefined references were detected, and both jobs exited successfully.
- Latest expanded FTS audit script runs `49809245857` and `49809273942` were still in progress at the last check. Their resulting `fts-panel-source-audit.txt` must be reviewed before considering the script validated.


## Device-side validation support

- Added `tools/synthink-device-audit.sh` on the integration branch (commit `8e9884f`). It is read-only and gathers touchscreen/I2C/IRQ, CPUFreq/scheduler, KGSL/display, memory/zRAM/swap/PSI, thermal/power-supply, USB/camera, mounts/modules and boot warnings. It does not change governor, clocks, thermal limits, touch settings or other kernel parameters.
- Run as root after boot and share the resulting `/data/local/tmp/synthink-audit.tar.gz` (or the directory if tar is unavailable). This provides the runtime evidence needed to diagnose FTS probe/touch and stuttering without blind source changes.


## 2026-12-16 — stuttering-focused review and FTS status correction

- User confirms build #207 is touch-safe on FTS. Treat this as device evidence for that build; do not replace, rewrite or retune the already-fixed FTS or NVT drivers as part of the stutter work unless new logs directly implicate them.
- Stuttering is now the primary open runtime issue. CI compile success cannot identify frame-time spikes, scheduler stalls, thermal throttling or storage/memory pressure. Keep diagnosis evidence-led: collect per-policy frequency/governor/thermal state, PSI/vmstat/zRAM, KGSL/devfreq and kernel warning logs during a reproducible workload.
- Source review identified the experimental CPU input boost as a risk to isolate: it attaches a global input handler, votes 960 MHz/1.2 GHz minimums for 120 ms after input with 30 ms debounce, and retains cpufreq policy references for the lifetime of the built-in driver. The current code does not implement explicit CPUFreq policy hotplug teardown/recreation. With input events arriving continuously, the boost can keep the minimum-frequency vote active and may increase heat or worsen thermal cycling. This is a plausible risk, not a proven cause of the user's stutter.
- Changed the integration script so `CONFIG_CPU_INPUT_BOOST` defaults to **n** (commit `c2c506f`). The feature remains opt-in for controlled A/B testing; no aggressive boost is active by default. A later redesign should use a policy lifecycle notifier and release/recreate QoS requests safely across hotplug before enabling by default.
- The source build uses a PERFORMANCE default governor according to the previous generated config audit, with WALT and schedutil support present. Do not switch governor blindly: compare frame-time/frequency/thermal traces first. A long sustained PERFORMANCE policy can increase heat and thermal throttling; adaptive schedutil/WALT may behave better or worse depending on the vendor integration.
- Other reviewed compile warnings remain non-fatal but open for static review: LZ4 1.11.1 large-stack convenience API warnings and deprecated fast-decompress calls; filesystem style warnings; unused DSI label; static EXPORT_SYMBOL modpost warning.
- Build #207 and its audit passed; the expanded FTS script runs #208/#209 were still in progress at the last check. Current branch update making CPU input boost opt-in will trigger another compile verification.


## Scheduler baseline experiment — 2026-12-16

- Found that the build workflow explicitly forced `CONFIG_CPU_FREQ_DEFAULT_GOV_PERFORMANCE=y` and also explicitly enabled `CONFIG_CPU_INPUT_BOOST`, overriding the earlier opt-in Kconfig default. That meant the previous change to make input boost optional had not actually disabled it in the built kernel.
- Corrected the workflow on the integration branch (commit `4313ceb`): default governor is now explicitly `schedutil`; WALT scheduler support and the optional WALT governor remain available; experimental CPU input boost is explicitly disabled. Build assertions require schedutil selected, performance governor unset, and CPU input boost unset.
- Rationale: a continuously active high minimum-frequency vote plus PERFORMANCE policy can raise heat and contribute to thermal cycling. This is a plausible stutter contributor, not confirmed root cause. Schedutil is a conservative adaptive baseline for controlled comparison; no universal performance improvement is claimed.
- The build workflow was restored from the last known-good complete revision after an intermediate editing operation corrupted its YAML tail. The final file is back to a complete 1,699-line workflow with only the intended governor/boost changes. Commit `4313ceb` has new NVT/FTS build run `217`, YAML/actionlint validation run `44`, and FTS audit run `31` in progress.
- Keep FTS/NVT driver sources unchanged. User confirms FTS touch is safe on build #207.


## Deep configuration review from build #207 artifacts

The full generated kernel `.config`, source/DTS audit archive and build log from successful build #207 were inspected (NVT configuration; FTS variant compiled separately in the same run):

- **CPU/scheduler:** WALT, schedutil governor code, HRTICK, PSI and MSM performance hooks are present. Build #207 selected PERFORMANCE and enabled the experimental CPU input boost; this is the configuration being changed in build #217 to schedutil + boost disabled.
- **Memory:** SWAP, ZRAM, ZSMALLOC, memory cgroups, memcg swap and PSI are enabled. ZRAM writeback is disabled. LZ4, LZO and ZSTD compression/decompression support are compiled; the selected active ZRAM algorithm and actual compression ratio must be checked on-device.
- **Thermal:** thermal core, CPU thermal, devfreq thermal, TSENS, QTI thermal and QTI DCVS thermal limits are enabled. Thermal control must remain intact; do not disable thermal throttling or raise safety limits to mask stutter.
- **GPU/display:** KGSL, Adreno 630 legacy SQE, Adreno-TZ and GPU bandwidth devfreq governors, DSI/DRM/panel stack, SDM845 display/GPU clock controllers, ARM SMMU and SDM845 interconnect support are enabled. Preserve the stock Tianma DSI panel default and existing display timings.
- **USB/storage:** USB DWC3 dual-role, Qualcomm DWC3 integration, QUSB2/HSUSB PHY, Type-C, QPNP USB-PD PHY, UFS/QTI UFS and SDHCI/MMC paths are enabled. Type-C TCPM is not selected; validate actual role/PD negotiation and data transfer against the device's existing Qualcomm role-switch path.
- **Charging/battery:** QPNP SMB2, QPNP fuel-gauge Gen3, SMB1355 slave charger, SPMI PMIC, battery profiles for E10 ATL/COS 4000mAh and DTS charger thermal-mitigation tables are present. Charging-current and thermal behaviour still require device-side checks.
- **Camera:** media/V4L2/camera-support core and Beryllium camera sensor/flash/regulator DTS nodes are present. The generated config did not expose a clearly selected Qualcomm camera stack symbol in the checked set; camera driver ownership may be in ROM/vendor modules. Verify camera module loading, sensor probe, preview, capture, flash and suspend/resume before calling this area complete.
- **Root:** KSU/BakaSU manual hooks, multi-manager support and module support are enabled in the kernel config. This does not prove Magisk, BakaSU manager or Resukisu root grants work on-device. AnyKernel's `NO_MAGISK_CHECK=1` only bypasses an installer check.
- **LZ4:** kernel LZ4 compression/decompression and crypto LZ4 are enabled. The 36-case upstream userspace round-trip test passed, but ZRAM runtime algorithm selection and kernel ZRAM read/write stress remain open.
- **Boot/DTB:** build #207 produced Image.gz-dtb plus five Beryllium DTBs and checked the appended FDT hashes. This is packaging/structure evidence, not a replacement for a device boot test. The user-confirmed boot on the Linux 4.9-based ROM remains the compatibility baseline.

Outstanding runtime gates: stutter frame-time trace and CPUFreq/thermal A/B on build #217; zRAM algorithm/ratio and memory-pressure test; camera stack probe/capture; USB role/data/PD tests; charging and battery reporting; thermal soak; root manager tests; DT2W/DT2S on both physical panel variants. FTS touch is considered safe on build #207 per user confirmation; keep FTS/NVT driver code unchanged.


## LZ4 callsite safety audit queued

- Added `.github/scripts/audit_lz4_calls.py` and wired it into the build workflow (commit `9c4b477`). It inventories in-tree uses of the upstream convenience compression APIs and deprecated `LZ4_decompress_fast*` functions, and verifies the Linux 5.4 workspace compatibility shim uses `LZ4_compress_fast_extState` / `LZ4_sizeofState()`.
- This follows build #207 warnings: upstream convenience compressor wrappers have 16,496-byte stack frames, and three deprecated fast-decompress exports are marked unsafe. The audit must establish whether any in-tree caller can reach those wrappers before deciding whether to remove exports or change call paths. No API was blindly replaced.
- Build #218 will upload `lz4-callsite-audit.txt` alongside the compile diagnostics. Build #217 is still running with schedutil + CPU input boost disabled.


- Extended `tools/synthink-device-audit.sh` (commit `9334a5e`) with SurfaceFlinger layer list, primary-display latency history, compositor frame/vsync summary and Android CPU usage. This helps correlate jank with CPU frequency, GPU, memory and thermal traces. Run with root as `sh tools/synthink-device-audit.sh`; it remains read-only.


## BakaSU optional post-execve compatibility check

- Reviewed the pinned upstream BakaSU v4.2.0-rc3 compatibility makefile and LSM implementation. The `ksu_handle_post_execve hook not found` message is an expected optional-hook branch for kernels without the legacy hook: upstream sets `KSU_COMPAT_NO_POST_EXECVE_HOOK` and installs the `bprm_committed_creds` LSM callback, which calls `ksu_handle_post_execve_common()`.
- The mandatory manual hooks checked in build #207 (execveat, faccessat, stat, newfstat_ret, fstat64_ret, sys_reboot) were all found. Thus the optional post-execve message is not a missing mandatory hook. Runtime manager/root grant and SELinux tests remain required.


## Full Beryllium platform config assertions added

- Added `.github/scripts/audit_platform_config.py` and wired it into build diagnostics (commit `1644eee`). It checks the expected CPUFreq/WALT/schedutil state, disabled experimental boost, SWAP/ZRAM/LZ4, TSENS/QTI thermal, Adreno 630/KGSL/devfreq, DRM/DSI, USB dual-role/Type-C/PD PHY, UFS/SDHCI, QPNP SMB2/FG Gen3/SMB1355 charging, media/V4L2 camera core, SMMU/interconnect and KSU/module/SELinux config.
- It also checks Beryllium camera sensor/flash DTS, charger/fuel-gauge references and stock Tianma display default. It deliberately does not equate camera DTS/media core with a functioning camera driver: source ownership/vendor module loading and sensor probe/capture remain runtime gates.
- The report is `platform-config-audit.txt` in build diagnostics. Build #219 will validate the new script/workflow; #217/#218 were already compiling before this extra audit step was added.


## FTS firmware selection safety detail

- Source inspection shows the updater routine is selected by the detected controller ID, while the firmware image is selected separately by the DTS `focaltech,project-name`. For this Beryllium e10 DTS, the selected image is `fw_ft8719_e10.i`; the configured controller type is FT8719, and the user confirms touch works on build #207.
- A second project mapping exists: `e5` selects `fw_ft3518_e5.i`, and the FT5452 updater handler is also present/registered. The filename alone does not prove the e5 image is valid for every FT5452 board. Keep this alternate pairing unchanged and do not force-flash it without the physical controller ID and vendor firmware provenance.
- This is an audit caution only; no FTS/NVT source or firmware payload has been changed. Beryllium's working e10/FT8719 path remains preserved.


- Expanded the platform audit to require MEMCG, Qualcomm USB extcon/EMU PHY and all three BakaSU automatic manual-hook modes (setuid, init.rc, input) in addition to KSU multi-manager and SELinux (commit `1ba547b`). This catches missing Android memory/USB integration and incomplete root-hook config rather than merely checking `CONFIG_KSU=y`.


- Expanded the platform config audit again (commit `d0c8030`) to verify Android Binder/BinderFS, ashmem, ION/Qualcomm heaps, EXT4/F2FS/FUSE/OverlayFS/TMPFS/EROFS, filesystem encryption, dm-verity/dm-crypt, cgroups/cgroup BPF and preemption support. These are part of the Android ROM boot/storage contract, not optional performance tweaks.


## CI audit stage result — build #219

- Both NVT and FTS jobs passed the LZ4 callsite audit step, scheduler/CPUFreq configuration assertions, FTS panel source audit (FTS job), and full Beryllium subsystem config audit. This validates the audit scripts against the downloaded kernel source and generated configs.
- The kernel/DTB compile and AnyKernel packaging stages were still running at the last check. The later #220/#221 runs add the expanded BakaSU hooks, Qualcomm USB extcon/EMU PHY, Android Binder/ION/filesystem/encryption assertions.


## Stuttering A/B validation plan

1. Preserve the known-working build #207 and its boot image/ZIP as the rollback baseline.
2. After #219/#221 passes compile and packaging, test the schedutil + input-boost-off build on the same ROM, with the same app/workload, display mode and comparable starting battery/temperature.
3. Capture `sh tools/synthink-device-audit.sh` as root immediately after reproducing a stutter. Compare SurfaceFlinger latency samples, CPUFreq governor/current/min/max, scheduler stats, KGSL/devfreq, PSI/vmstat/zRAM and thermal zones against #207.
4. Do not simultaneously change GPU clocks, refresh rate, thermal limits, ZRAM algorithm or touch drivers. One variable at a time is needed to attribute any improvement/regression.
5. Keep #207 available for rollback. The schedutil build is a controlled experiment, not a declared final tuning.


## Double-tap gesture distinction

- NVT and FTS source both expose a double-tap/wakeup gesture path and map the double-click gesture to a wake key; the existing DSI panel-hold/suspend hooks are present. The DT2W source integration audit passed.
- DT2S (double-tap-to-sleep) is commonly a ROM/launcher action that turns the display off, not a touchscreen-controller firmware gesture. The kernel-side `double_tap` sysfs/common-ops nodes configure gesture state; they do not alone prove the ROM's DT2S action. Keep both drivers unchanged and verify DT2W wake plus DT2S screen-off/wake behaviour on the actual ROM.



## 2026-12-16 — follow-up CI build #220 (run 49812556283)

- GitHub Actions run: https://github.com/synarwars/SynThink-5.4/actions/runs/49812556283
- Run conclusion: success. Both independent matrix jobs, `build (FTS)` and `build (NVT)`, completed successfully.
- Each job passed source archive verification, touchscreen path selection, Beryllium configuration checks, platform configuration audit, kernel + DTB compilation, AnyKernel3 ZIP validation, diagnostic artifact upload and flashable ZIP artifact upload.
- The NVT job correctly skipped the FTS-only optional AVDD patch and FTS controller audit; the FTS job executed those FTS-specific steps. Keep the two panel builds isolated.
- LZ4 v1.11.1 upgrade step, in-tree API/callsite audit and 36-case upstream round-trip test passed in both jobs. Upstream release notes identify v1.11.1 as the point fix restoring safe legacy `LZ4_resetStreamHC()` behavior on dirty state; this does not replace kernel-side and device-side decompression testing.
- BakaSU Linux 5.4 manual-hook integration and Neutron Clang 23.0.0git build passed. This is compile/config evidence only; Magisk, BakaSU manager, Resukisu, SELinux grants and module persistence remain separate runtime tests.
- FTS/NVT gesture lifecycle source integration and the Beryllium DTBs compiled. DT2W/DT2S operation on physical panels is not certified by CI.
- The workflow internally generates `Image.gz-dtb` for compile/package validation. Per user instruction, do not present it as a final deliverable yet.
- Important scope note: this repository currently stores the audit and CI workflow; the kernel source archive is downloaded and checksum-verified by the workflow into the runner workspace. A green CI build therefore proves that the pinned external source built successfully, not that the full upstream kernel tree is version-controlled in this repository.

### Next framework — runtime certification before tuning

1. Freeze this successful FTS/NVT build as the compile baseline; do not modify the known-fixed FTS or NVT driver code without device logs proving a regression.
2. Obtain separate FTS and NVT device evidence: controller identity, input-device registration, multitouch, IRQ, firmware selection, DT2W wake, DT2S screen-off, and repeated suspend/resume. Preserve the current FTS e10/FT8719 firmware mapping; do not infer that the e5/FT5452 firmware pairing is valid from its filename.
3. Run root tests independently for Magisk and BakaSU/ReSukiSU. Verify install/update/uninstall, root grants, SELinux, boot persistence and module service execution. Do not claim compatibility from the AnyKernel installer bypass flag.
4. Run controlled stutter A/B against the known-good baseline with one variable changed at a time. Capture frame-time/SurfaceFlinger, CPUFreq/scheduler, KGSL, PSI/zRAM, thermal and storage traces; do not stack CPU/GPU boosts or weaken thermal protection.
5. Complete camera preview/capture/flash, USB MTP/PTP/ADB/OTG, charging/PD, memory-pressure/ZRAM, thermal-soak and cold/warm reboot tests.
6. Only after those gates pass, prepare the final image/ZIP release. Do not claim a verified Linux 4.9-ROM boot for this new build until the user confirms an actual device boot; the earlier user-confirmed boot is a baseline, not proof for every later change.
