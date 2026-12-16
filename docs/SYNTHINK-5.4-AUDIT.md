# SynThink 5.4 — audit and work tracker

Last audited: 2026-12-16 (UTC+7)
Repository: https://github.com/synarwars/SynThink-5.4
Active development branch: `fix/hydra-stock-display-baseline`
Latest successful CI build commit: `2ff78a7751f737e64aa0aa564e2a1a240c526465` (Actions #237; runtime rejected)
Target device: Xiaomi POCO F1 (Beryllium), Snapdragon 845.
Kernel source package: `source-5.4.302`, SHA-256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`.
Kernel release: `5.4.302-SynThink`.

## Current CI evidence

- Build workflow run #237 (`49836718807`, commit `2ff78a7751f737e64aa0aa564e2a1a240c526465`) completed successfully for both FTS and NVT; both 29-step jobs passed.
- Both jobs passed source archive verification, isolated panel selection, platform config audit, touchscreen-source SHA-256 immutability, kernel + five Beryllium DTB compilation, AnyKernel3 archive validation and artifact upload.
- FTS flashable ZIP SHA-256: `b960a533163c2649a5ddd25cd0bf2e0e5aaa3f355542796ef91c0751113f0b76`; NVT flashable ZIP SHA-256: `b941622ad8820e232f3e904581e22858fe7ce48b2293149f17fc8da06d408bb0`.
- User reports #237 still fails DT2W on both variants and retains severe scrolling stutter / touch-to-launch delay. Reject both artifacts for daily use; CI success is compile/package evidence only.
- Lightweight diagnostic shell workflow added in commit `9650299f8c9f3102967ad164c6f04d22471b886e`; result pending at audit snapshot.
- Pull request #1 remains **open, draft, and not merged**.
- Pull request #1 remains **open, draft, and not merged**. Its head is the active development branch. Do not describe its contents as merged into `main`.

## Completed source/build work

- Linux 5.4.302 build pipeline with the pinned source archive and Neutron Clang toolchain.
- Separate FTS and NVT build paths. The NVT matrix correctly skips the FTS-only AVDD patch and FTS-specific audit.
- Beryllium DTB compilation and AnyKernel3 ZIP integrity/required-entry checks.
- FTS controller/source audit: FT5452 and FT8719 update handlers/registrations exist; configured Beryllium e10 path selects FT8719 and `fw_ft8719_e10.i`. The alternate e5 mapping selects `fw_ft3518_e5.i`; do not assume that filename proves a safe FT5452 firmware pairing. Physical controller ID and vendor/project mapping must be confirmed before any firmware update.
- Existing NVT and FTS gesture/suspend source integration is compiled in the two matrix paths. Preserve current driver sources; do not perform speculative rewrites.
- LZ4 upstream v1.11.1 import plus Linux 5.4 workspace/API compatibility wrappers, callsite audit and 36-case userspace round-trip test pass in CI.
- BakaSU Linux 5.4 manual-hook integration and required-hook source checks pass.
- WALT support is included; default governor is set to schedutil in the generated build config.
- CPU Input Boost is opt-in and explicitly disabled in the generated build config pending device profiling.
- NTSYNC is not present in the #237 reproducibility manifests or diagnostics outputs (`drivers/misc/ntsync.c`, `include/uapi/linux/ntsync.h`, and `ntsync.ko` are marked missing). Remove the earlier claim that it is built; treat NTSYNC as not implemented/validated in this candidate.
- Platform config audit covers CPUFreq/scheduler, memory/ZRAM, thermal, KGSL/Adreno, DRM/DSI, USB/Type-C/PD, UFS/SDHCI, charging/fuel gauge, media/V4L2, Binder/ION/filesystems, modules and root-related config.

## Stuttering-first engineering decision

Use the generated schedutil + WALT-enabled + CPU_INPUT_BOOST-disabled configuration as the controlled candidate baseline. This is a test configuration, not yet a proven smoother configuration. Do not enable input boost or change GPU clocks, refresh rate, thermal limits, ZRAM algorithm, I/O scheduler, or touchscreen code at the same time.

The stutter protocol and data collection requirements are in [STUTTER-AND-ROM49-VALIDATION.md](STUTTER-AND-ROM49-VALIDATION.md). The existing read-only collector is `tools/synthink-device-audit.sh`.

## Runtime validation still open

- Boot and stability on the exact user ROM based on Linux 4.9; CI compilation against Linux 5.4 cannot prove cross-version ROM boot compatibility.
- FTS and NVT physical-panel identification, input registration, IRQ, multitouch, firmware, repeated suspend/resume, DT2W wake and DT2S screen-off/wake behaviour.
- Magisk and BakaSU/ReSukiSU installation, root grants, SELinux behaviour, module service/persistence and OTA/update/uninstall.
- Stutter/frame-time A/B measurements against the known-good boot baseline.
- ZRAM algorithm, compression ratio, swap-in/out and memory-pressure/OOM stress.
- GPU/display load, refresh/vsync, panel ESD recovery and backlight behaviour.
- Thermal soak/throttling and charging/battery telemetry.
- Camera sensor probe, preview, capture and flash.
- USB MTP/PTP/ADB/OTG role negotiation, transfer integrity and charging/PD.
- Cold boot, warm reboot, recovery boot, sleep/wake and long-duration stability.

## Release policy

- Keep standalone `Image.gz` delivery deferred as requested.
- Do not label CI ZIPs as boot-tested.
- Keep the last user-confirmed Linux 4.9-ROM boot as rollback baseline.
- Do not merge PR #1 or promote a release until branch review, artifact inspection and device runtime gates are complete.
- Record test device, exact ROM/build, panel/controller ID, artifact SHA-256, logs and pass/fail outcome for each device test.


## Follow-up audit — 2026-12-16 (user-confirmed ROM 4.9 baseline)

### Boot baseline clarification
- User confirms that an earlier SynThink 5.4 kernel build has already booted on the target ROM based on Linux 4.9. Treat that exact tested build/artifact and its device configuration as the known-good regression baseline.
- This confirmation does **not** automatically certify the later #225 candidate. Keep the #225 FTS/NVT outputs in candidate status until each is booted and tested on the same ROM, with the panel variant recorded.
- The exact successful baseline build number, artifact SHA-256, ROM fingerprint and device logs should be attached to the next test record when available.

### Touchscreen preservation / build mutation finding
- User instruction is to preserve the already-fixed FTS and NVT drivers and audit them, not replace or casually rewrite them.
- Review of the current build workflow found two NVT source mutation steps: (1) add `novatek,NVT-ts` to the NVT OF match table and (2) alter NVT IRQ-wake enable/disable state in suspend/resume. The workflow also applies an FTS-only optional AVDD regulator patch.
- These are existing workflow mutations, not a new upstream driver replacement. Do not remove or extend them blindly: first compare their exact output against the user-confirmed boot/touch baseline. If already required for that baseline, preserve and document them; if not, convert the build to read-only source checks and restore the known-good driver implementation.
- FTS/NVT remain isolated matrix variants because the Beryllium DTS shares touch IRQ/reset resources. Never enable both controllers in one device tree.
- FTS audit currently verifies FT5452/FT8719 updater presence and registration, but firmware filename/project mapping is not enough to authorize flashing. Keep the configured e10/FT8719 path and do not force a firmware update without the physical chip ID and vendor/project provenance.

### Next engineering phase (before performance tuning)
1. Establish exact baseline artifact + ROM fingerprint + FTS/NVT panel ID and preserve rollback.
2. Produce a source-diff report of every build-time patch against the pinned source archive, especially NVT, FTS, DTS, display, scheduler and memory code.
3. Verify boot-image/DTB/DTBO and vendor module ABI contract against the Linux 4.9 ROM; collect module load failures and sysfs/procfs compatibility.
4. Run the same workload A/B for frame-time/jank, CPUFreq/WALT, KGSL, PSI/vmstat, ZRAM, thermal and I/O. No speculative clock/thermal changes.
5. Complete FTS/NVT probe, touch, IRQ, multitouch, firmware-version and repeated suspend/wake tests; verify DT2W and ROM-driven DT2S separately.
6. Complete camera probe/capture, USB MTP/PTP/ADB/OTG, file-transfer integrity, charging/PD, root-manager, ZRAM/OOM and long-soak tests.
7. Only after all gates pass, promote the candidate. Standalone Image.gz remains deferred.

### Evidence boundary
- CI #225: FTS and NVT compile/package PASS; this is not a runtime boot or stability result.
- User-confirmed earlier baseline: booted on Linux 4.9-based ROM; preserve it as the rollback/reference point.
- Candidate #225 boot, stutter A/B, panel runtime and subsystem stress: still pending device evidence.


### Expanded build-time mutation inventory (verified from workflow #225)
The successful CI jobs did more than compile the pinned source. The workflow applies these source edits in the temporary build tree:
- NVT: OF compatible alias, IRQ-wake state tracking in suspend/resume, and calls into the DSI panel-hold helper for DT2W.
- FTS: optional AVDD regulator handling, DRM early-blank suspend ordering, and DSI panel-hold calls for DT2W.
- Display: adds a Beryllium DSI TDDI panel power/reset hold primitive and registers an ESD error-flag GPIO/IRQ recovery path in the Qualcomm DSI/SDE connector.
- Scheduler: injects a separate WALT governor and optional CPU input-boost driver; the final config selects schedutil and leaves CPU input boost disabled.
- Other integrations: NTSYNC backport and LZ4 v1.11.1 with Linux 5.4 compatibility wrappers.

**Preservation warning:** these are real build-time source modifications, including edits to the user-confirmed fixed FTS/NVT drivers and display stack. CI success proves they compile in this source/configuration, not that their IRQ, locking, panel-power, suspend/resume or ESD lifecycle is correct on hardware. Before another feature/tuning change, compare each patch's resulting source against the exact build #207 known-good tree/artifact and inspect the full patch lifecycle. Keep the known-good FTS/NVT implementation unchanged unless a specific regression/fix is demonstrated and tested. Do not represent DT2W as verified solely because the patch step and compile passed.

### CI #225 step-level result
Both FTS and NVT jobs passed every applicable step, including NVT binding/wake patch, DT2W panel-hold integration, ESD IRQ recovery, LZ4 audit/tests, BakaSU integration, config audits, kernel/DTB build and AnyKernel packaging. The FTS-specific AVDD and FTS controller audit steps were correctly skipped in the NVT job; FTS controller audit ran in the FTS job. This is source/build evidence only.


### Repository/source layout note
- The Git repository currently contains the CI workflow, source-transformation/audit scripts, device diagnostic collector and documentation; the complete Linux kernel source tree is not checked in as a normal repository subdirectory.
- CI downloads the pinned `source-5.4.302` release archive, verifies its SHA-256, then applies the workflow transformations in the runner's temporary workspace. Therefore source reproducibility depends on retaining the exact source release asset, checksum, toolchain pin and ordered patch scripts.
- For the next framework phase, preserve a machine-readable patch manifest and per-patch before/after hashes (especially FTS/NVT and display), and archive the final transformed source diff with every candidate build. This makes the tested Linux 4.9 boot baseline reproducible and allows regressions to be bisected without changing the working panel drivers.


## Next framework — reproducible build and stutter control (2026-12-16)

### User direction
- Treat the earlier successful Linux 4.9-ROM boot as the accepted compatibility baseline. Do not spend the next phase repeating a generic ROM compatibility audit; prioritize forward kernel work and regression prevention against that baseline.
- Keep standalone `Image.gz` deferred.
- Preserve the already-fixed FTS and NVT drivers; do not replace either driver. Keep FTS and NVT outputs as separate variants.

### Implemented in repository
- Added `.github/scripts/write_build_manifest.py` to generate a deterministic SHA-256 provenance record for the source archive, repository commit, workflow run, selected FTS/NVT variant, kernel config, image and critical touchscreen/display/LZ4/NTSYNC/scheduler source files.
- Updated `.github/workflows/build.yml` to run the manifest generator for every panel variant and include `REPRODUCIBILITY-MANIFEST.txt` in the build diagnostics artifact. Missing source paths are marked explicitly rather than silently omitted.
- The new manifest step is observational only: it does not modify kernel source, configuration, panel drivers or performance policy.

### Validation status of this change
- Repository script and workflow edits are committed on the active development branch.
- A new GitHub Actions run triggered by this workflow change must pass both FTS and NVT jobs before the manifest feature is considered CI-validated.
- The manifest makes build provenance easier to reproduce; it does not itself demonstrate a boot or stutter improvement.

### Forward stuttering work order
1. Keep schedutil as the controlled default, WALT support retained, and CPU Input Boost disabled until device frame-time evidence justifies enabling it.
2. Use per-build manifests to compare config and source fingerprints before performance A/B tests.
3. Add read-only runtime telemetry for frame timing, CPUFreq residency, scheduler load, KGSL/devfreq, PSI/vmstat, ZRAM, thermal and I/O. Avoid simultaneous tuning changes.
4. Optimize only after identifying a repeatable bottleneck; preserve rollback to the confirmed working baseline.
5. Continue independent FTS/NVT DT2W wake and DT2S screen-off validation without replacing their drivers.
6. Complete runtime subsystem checks for memory/ZRAM, GPU/display, thermal, camera, USB transfer/OTG, charging and root features.

### Current build evidence boundary
- Previous run #225: FTS and NVT compile/package PASS.
- Earlier user-confirmed build: boots on the Linux 4.9-based ROM.
- Candidate #225 and subsequent builds: device boot/runtime results are not inferred from CI; record actual results when supplied by device testing.


### Stutter telemetry tooling added
- Added `tools/synthink-stutter-sample.sh`, a read-only periodic sampler for CPUFreq, KGSL, memory/swap, ZRAM, PSI, thermal zones, SurfaceFlinger latency, scheduler stats and vmstat.
- Added CI syntax/guard validation for both Android diagnostic shell scripts in the build workflow. The new sampler is included in the workflow push-path filter.
- The sampler does not tune the device. It is intended to collect comparable baseline/candidate traces before any performance parameter is changed.
- Validation state: workflow syntax validation run #49 passed for commit `c3f587db7a62aac3420316888210fa3decb4f1bc`. Full FTS/NVT kernel build #227 is still in progress; the shell script validation step is part of that build and is not yet confirmed.


### Latest CI status — 2026-12-16
- Workflow syntax validation #49: PASS (commit `c3f587db7a62aac3420316888210fa3decb4f1bc`).
- Full FTS/NVT build #227: IN PROGRESS (same commit); waiting on Android diagnostic script syntax/guard checks, kernel+DTB compilation, AnyKernel packaging and manifest generation.
- Earlier reproducibility-manifest build #226: still in progress at last check; its source commit predates the stutter sampler validation step.
- Do not label the new manifest/sampler as fully validated until #227 finishes successfully.

## CI follow-up — repository checkout prerequisite

- The latest full build attempt (run 49821604829, commit c3f587d) failed before source download in both FTS and NVT jobs.
- Root cause: the workflow invoked `tools/synthink-device-audit.sh`, `tools/synthink-stutter-sample.sh`, and later `.github/scripts/write_build_manifest.py` without first checking out the SynThink repository. The runner therefore had no repository working-tree files; this was a workflow orchestration failure, not a kernel compile or touchscreen-driver failure.
- Fix committed on the development branch: add `actions/checkout@v4` before dependency installation and repository-tool validation. Commit: `1ead85b634cd104921bc68f56c134adf889a9fa8`.
- Required revalidation: both panel jobs must pass script validation, download and verify the pinned source archive, build and package independently, and include the per-variant reproducibility manifest. No build/boot success is claimed until the new Actions run completes and the artifacts are inspected.

## CI follow-up — second validation assertion corrected

- Build #228 (run 49822363877) confirmed the checkout prerequisite fix worked: both jobs checked out the repository and reached the diagnostic-script validation step.
- The next failure was a stale case-sensitive grep assertion: the sampler documents `Does not change governors...` (capital D and plural), while workflow expected lowercase singular `does not change governor`. Both shell scripts passed `bash -n`; failure was only this text assertion.
- Corrected workflow assertion to case-insensitive plural match: `grep -qi 'does not change governors' tools/synthink-stutter-sample.sh`.
- Fix committed as `8fafd079ab2fcfa4d71a0ba238e76da80cb6ad0d`. Build #229 / syntax validation are the next required checks. Kernel source and panel drivers have not yet been reached by build #228.

## Touchscreen reference cross-check — FT5452 / FT8719 and wake support

External reference review (read-only; no touchscreen source changes):

- Upstream FocalTech support explicitly distinguishes FT5452 (up to 5 touch points) from FT8719 (up to 10 touch points). The upstream patch series identifies FT8719 on the Xiaomi POCO F1 EBBG variant and FT5452 on Shift6mq. Reference: https://lkml.iu.edu/hypermail/linux/kernel/2405.2/04443.html
- A later SDM845 device-tree correction explicitly warns that the Shift6mq controller is FT5452, not FT8719, and removes `wakeup-source` because it prevented regulators/IRQ from being disabled during suspend until low-power/tap-to-wake is actually implemented and tested. Reference: https://lkml.iu.edu/2510.2/10683.html
- Therefore FT5452 and FT8719 support must remain separate, identified by real controller ID / panel-DT provenance. Do not infer physical controller from a generic FTS label or blindly transplant another device's DTS. Do not alter the already-fixed FTS/NVT driver implementation based only on these references.
- DT2W/DT2S acceptance requires verifying the actual IRQ wake path, suspend/resume ordering, regulator state, panel power/hold sequence, and a physical wake/sleep test. A DTS `wakeup-source` property or successful compilation alone is not proof. Preserve normal deep-suspend power-down when gestures are disabled.
- Source audit run #38 and build #229 are running against commit `8fafd079ab2fcfa4d71a0ba238e76da80cb6ad0d`; do not claim driver/build validation until their reports and artifacts complete.


## CI verification update — build #229 (2026-12-16)

- Build run #229: https://github.com/synarwars/SynThink-5.4/actions/runs/49823051975 — PASS on tested workflow commit `8fafd079ab2fcfa4d71a0ba238e76da80cb6ad0d`.
- Both isolated jobs completed successfully: FTS and NVT. Each passed source archive download/verification, config and platform audits, kernel + five Beryllium DTB compilation, NTSYNC module build, AnyKernel3 ZIP integrity/required-entry checks, and artifact upload.
- Workflow syntax run #51: https://github.com/synarwars/SynThink-5.4/actions/runs/49823052155 — PASS.
- FTS source audit run #38: https://github.com/synarwars/SynThink-5.4/actions/runs/49823052074 — PASS.
- Artifacts: FTS flashable ZIP artifact ID `17013521133`; NVT flashable ZIP artifact ID `17013189198`. Diagnostics artifact IDs: FTS `17014490252`, NVT `17013254122`.
- Important: the tested workflow commit is `8fafd079...`; current development branch head is newer, `2be5d215afeea90ca59f1de65e18a31b9db65239`. Do not attribute #229's build result to the newer head until it is rebuilt.
- CI success is compile/package evidence only. No device boot, touchscreen operation, DT2W/DT2S, camera capture, USB transfer, charging, thermal stability, ZRAM behavior, or stutter A/B result is established by this run.

## Touchscreen preservation policy — follow-up required

A review of the current build workflow found that its temporary source transformation steps still modify touchscreen-related source during CI: the FTS optional-AVDD patch, NVT OF/IRQ-wake and suspend/resume patches, and shared panel-hold/DT2W helper insertion. This conflicts with the user's latest instruction to preserve the already-fixed FTS and NVT implementations and audit them only. The generated #229 artifacts therefore must not be treated as final untouched-driver candidates. Next workflow revision must remove touchscreen-driver mutation steps, retain read-only FTS/NVT source audits and separate DTS selection only where required to build the physical controller variant, then rebuild both variants and compare touchscreen-source hashes against the pinned source archive. Do not change firmware blobs or force a controller mapping.

## Next engineering stage

1. Make CI read-only with respect to FTS/NVT driver source and add a hash guard proving no touchscreen source file changes between source extraction and packaging.
2. Expand FTS audit to report controller ID table, updater registration, firmware selection by project string, GPIO/IRQ/regulator/pinctrl and gesture suspend/resume paths. Keep FT5452 and FT8719 distinct; verify the physical panel before choosing firmware.
3. Expand NVT audit to verify OF compatible matching, probe/input registration, gesture switch, IRQ wake reference balance, suspend/resume and panel power ordering without editing source.
4. Continue the stutter-first framework: preserve the confirmed Linux 4.9 ROM boot baseline, collect matched telemetry, and tune one variable at a time. Keep CPU Input Boost disabled and thermal safeguards unchanged pending A/B evidence.
5. Audit the camera vendor stack and runtime module/probe path separately from generic media/V4L2 config; complete USB/Type-C/PD, UFS, charging/fuel-gauge, thermal, GPU/display, ZRAM/swap and root runtime checks.
6. Keep standalone `Image.gz` deferred. Do not merge PR #1 without explicit user approval.


## Touchscreen source preservation CI revision

- Commit `04488b2646a120cb7633ce53021d18431700ed3d` removes the CI-only FTS optional-AVDD patch, NVT driver OF/IRQ-wake/suspend-resume patches, and Akedore touch panel-hold source insertion.
- Added `.github/scripts/audit_touchscreen_immutability.py`: snapshot and verify SHA-256 for every file under `drivers/input/touchscreen`; any add/remove/change between pristine source extraction and the build gate fails the job.
- Added `.github/scripts/audit_nvt_panel.py` for read-only NVT compatible, gesture, IRQ-wake, suspend/resume and input-registration source inspection.
- Workflow syntax run #52 (49830058977) passed on commit `04488b2...`.
- Build #230 (49830058982) and FTS audit #39 (49830058811) were queued/in progress at this audit update. Their results are pending.
- DTS node isolation remains a build-selection transformation because NVT and FTS share physical IRQ/reset resources. Driver source must remain byte-identical; no FTS firmware blob is changed.


## User-reported runtime regression — 2026-12-16

The user reports that the latest kernel build boots to the ROM splash screen but becomes stuck there after approximately five minutes, and scrolling stutter is substantially worse than before. Exact flashed artifact/commit has not yet been identified. Treat the affected build as REJECTED for daily use and heavy gaming until root cause is identified. Do not describe compile success as runtime stability.

### Immediate engineering response

- Build #229 (commit `8fafd079ab2fcfa4d71a0ba238e76da80cb6ad0d`) passed compile/package CI, but its pipeline still applied temporary FTS/NVT and panel-hold edits. It is not a safe untouched-driver candidate.
- Build #230 (workflow commit `04488b2646a120cb7633ce53021d18431700ed3d`) has passed the FTS/NVT source immutability gate and platform config audit in both variants; at the time of this note, kernel/DTB compilation was still running. No boot evidence exists for it.
- Build #230 still injects optional CPU Input Boost source and an optional WALT cpufreq governor source. CPU Input Boost is explicitly disabled in the final config and schedutil remains the default; WALT scheduler support is enabled. Do not assume these options improve latency. Validate effective `.config` and runtime governor before any tuning.
- The workflow also changes display ESD recovery, LZ4, NTSYNC and BakaSU integration; each needs isolated runtime validation. Avoid broad additional changes until a failing log identifies the responsible subsystem.
- Added `tools/synthink-boot-diagnostic.sh`, a read-only collector for pstore/last_kmsg, dmesg, all logcat buffers, boot identity, scheduler/IRQ/memory stats, CPU/GPU frequencies, thermal zones, ZRAM and SurfaceFlinger. Review/redact its archive before public sharing because Android logs can contain private notifications and identifiers.

### Required evidence before next tuning

1. Identify exact flashed ZIP/variant and its embedded build manifest (commit, Actions run, panel variant and config hash).
2. Collect pstore/ramoops or `/proc/last_kmsg` immediately after the freeze/reboot; also capture `logcat -b all` and `dmesg` around the failure if ADB remains available.
3. Compare the same workload and starting temperature against the user's previously confirmed Linux 4.9 booting baseline. Capture SurfaceFlinger frame latency, scheduler run-queue delays, IRQ/workqueue latency, KGSL frequency, memory pressure and thermal throttling.
4. Keep CPU Input Boost disabled, schedutil default, thermal protection intact, and no GPU/CPU overclock until a controlled A/B test supports a change.
5. Do not publish Image.gz or label any ZIP as daily/game-ready until the device remains stable through extended idle, scroll, camera, USB/data, charging and thermal tests.


## Build #231/#232 scheduler-audit failure and correction — 2026-12-16

- Build #231 (run 49833013970, commit `7679303643e2c63cadd7b7ddc3096069704d1b89`) and #232 (run 49833055464, commit `a24de0dc15a25070762fc5b95c124f5d47604792`) failed before kernel configuration/compilation in the same audit step.
- Exact cause from the Actions log: the audit unconditionally required `kernel/sched/cpufreq_walt.c`, but that file does not exist in the pinned source archive. The stock `kernel/sched/cpufreq_schedutil.c`, `kernel/sched/sched.h`, and `kernel/sched/walt/` directory do exist. This was a false assumption in the audit, not a kernel compiler failure.
- Corrected in commit `9dd12c3fd7776eb884c3ce2552f18d10ad33402f`: audit now requires stock scheduler headers/schedutil source, records whether a standalone WALT governor file exists, and does not fail merely because it is absent. It does not inject WALT or alter governor/input-boost config.
- Build #233 (run 49834774332), FTS audit #42 (49834774300) and workflow validation #55 (49834774280) were queued on the corrected commit at the time of this update.
- User reports a flashed candidate hangs at the ROM splash after approximately five minutes and has much worse scroll stutter plus severe touch/app-launch delay. The exact flashed artifact and commit are not yet identified. Mark that candidate as rejected for daily use; do not conflate this runtime report with the separate CI audit failure.
- No evidence currently establishes whether the runtime hang is watchdog/reset, display pipeline, thermal, memory pressure, storage/I/O, root integration or another cause. Obtain pstore/ramoops/last_kmsg and logcat/dmesg from the affected device before attributing cause.


## Build #230 final result and diagnostic coverage update

- Build #230 (run `49830058982`, commit `04488b2646a120cb7633ce53021d18431700ed3d`) ultimately completed successfully for both FTS and NVT. Each job passed compilation, five Beryllium DTB builds, AnyKernel3 archive checks, source immutability verification and artifact upload.
- Flashable artifacts: FTS `17016487046` (24,435,396 bytes), NVT `17015454704` (24,336,885 bytes). Diagnostics artifacts: FTS `17016622004`, NVT `17015254927`.
- User-reported splash hang and severe input/scroll delay remain unresolved. Build #230 has compile/package evidence only and must not be promoted to daily/game-ready. The exact flashed artifact still needs confirmation.
- Diagnostic collector `tools/synthink-boot-diagnostic.sh` now includes input-service, cpuinfo, meminfo, gfxinfo, full SurfaceFlinger, scheduler debug, diskstats and cpufreq time-in-state captures. CI workflow commit `555e0c365b169a4dfd46a55848f7400f89f6c988` adds Android shell syntax validation for this script.
- Build #233 (run `49834774332`) is testing the corrected scheduler source audit on commit `9dd12c3...`; build #234 (run `49835031030`) and workflow validation #56 (`49835031058`) are queued on the current head. Do not infer results until each run completes.


## Root installer compatibility correction

- Review of the pinned AnyKernel3 core found the package explicitly set `NO_MAGISK_CHECK=1`, which disables its built-in detection of an already Magisk-patched ramdisk and associated compatibility handling.
- Removed that override in commit `fc293eb35f336c164ffc6d911135860ad075c2d9` and added a packaging assertion that the override is absent. AnyKernel3's own Magisk detection path is now left enabled; it retains the existing boot ramdisk and handles Magisk-patched images using upstream logic.
- BakaSU is still integrated using Linux 5.4 manual hooks, with `CONFIG_KSU`, `CONFIG_KSU_MANUAL_HOOK` and multi-manager support enabled. This is compile/config evidence; manager installation, su grants, modules and OTA/boot persistence still require device testing.
- Build #230 ZIPs predate this Magisk installer correction. The next build will be the first CI candidate containing the change; do not treat it as runtime verified.


## 2026-12-16 — Actions #225 reference and audit correction

- User identified Actions build #225 as the problematic reference. The run is **completed/successful at CI level** for both FTS and NVT jobs (run ID 49813685427, source commit d2540b3e129bd4364d4973875d743d1918b49275). CI success does not establish on-device boot stability; the reported ~5-minute splash hang and severe input/scroll latency remain unresolved until runtime logs are collected.
- Later candidate #236 (run ID 49835340091, commit d4a54e41e26de445c046c63e6d31d2e4ca71d9bb) failed at the platform-config audit before kernel compilation. The audit incorrectly required a standalone CONFIG_CPU_FREQ_GOV_WALT symbol although WALT is represented by CONFIG_SCHED_WALT in this source, and incorrectly treated an absent disabled CONFIG_CPU_INPUT_BOOST as a failure.
- Corrected audit semantics: require SCHED_WALT, do not require a separate cpufreq WALT governor, and treat an absent bool option as disabled when the expected value is n. This changes CI validation only; it does not modify kernel drivers, touchscreen source, scheduler code, or runtime tuning.
- FTS and NVT touchscreen source remains protected by the SHA-256 immutability gate. LZ4 v1.11.1 and its Linux 5.4 compatibility checks remain in the build workflow.
- Next gate: rerun both FTS/NVT builds; require config audit, touchscreen immutability, kernel+DTB compilation, packaging and artifact integrity to pass before producing a candidate ZIP. Do not claim daily/game stability without device tests.


## Build #227 rejection and current build #237 status — 2026-12-16

- Actions #227 (run ID 49821604829, commit `c3f587db7a62aac3420316888210fa3decb4f1bc`) failed in both FTS and NVT jobs. Logs identify CI tooling failures, including a missing `.github/scripts/write_build_manifest.py`; diagnostics artifacts were only 395 bytes and no valid flashable kernel candidate was produced.
- User reports #227 DT2W is broken on both FTS and NVT, with severe scroll stutter and delayed touch/app/OS interaction still present. Reject #227 for daily use. Keep both touchscreen driver implementations unchanged; audit only DTS/IRQ/wakeup/suspend integration and runtime policy.
- Build #237 (run ID 49836718807, source commit `2ff78a7751f737e64aa0aa564e2a1a240c526465`): NVT matrix job completed successfully through kernel/DTB build, AnyKernel3 packaging and artifact upload. FTS matrix job is still running at this audit snapshot. Do not label the combined build successful until FTS completes.
- #237's NVT CI pass proves build/package checks only. Device boot on the Linux 4.9-based ROM, DT2W/DT2S, touch latency, sustained scrolling, splash stability, root manager behavior and hardware runtime remain unverified.
- LZ4 v1.11.1 stays in place. Do not change FTS/NVT source, overclock, governor defaults, ZRAM algorithm or thermal limits as speculative fixes. Keep standalone Image.gz deferred until the final stage.


## Build #237 device rejection and follow-up work — 2026-12-16

### CI and artifact inspection
- Actions #237 (run ID `49836718807`) completed with overall conclusion `success`; FTS job `153559015665` and NVT job `153559015138` both completed `success`, 29 steps each.
- Flashable artifacts are separate FTS and NVT AnyKernel3 ZIPs. SHA-256 values are recorded above and in the diagnostics manifests. Their contents passed ZIP/required-entry checks; on-device flash/boot is not verified by CI.
- Both variants passed the platform config audit. Current candidate config uses schedutil default, WALT enabled, CPU Input Boost disabled, ZRAM/LZ4, KGSL, DRM/DSI, thermal, USB/Type-C, UFS, charging and camera media-core symbols. This is not proof of runtime operation or performance.
- Touchscreen source immutability verification passed. The FTS/NVT driver source files were not modified by the build. Panel-specific DTS selection remains separate per variant.

### Runtime report
- User reports #237 still has no working DT2W on either FTS or NVT, severe scroll stutter and very delayed touch-to-app/OS response. Both #237 ZIPs are rejected as daily-use candidates.
- Root cause is not established because no paired device logs or performance traces are attached. Do not make kernel tuning changes based only on symptoms.
- NVT static audit reports driver OF compatible `novatek,NVT-ts_mi845` versus DTS compatible `novatek,NVT-ts`, and no literal `disable_irq_wake` call. This is a source-review lead only; inspect actual I2C match fallback and IRQ wake lifecycle. Do not edit the fixed NVT driver.
- FTS static audit confirms configured `FTS_CHIP_TYPE _FT8719` and presence/registration of FT5452 and FT8719 updater handlers. The selected firmware for e10 is `fw_ft8719_e10.i`; the alternate e5 image is named `fw_ft3518_e5.i`, so FT5452 firmware compatibility is not established. Physical chip ID and vendor/project provenance are required before changing firmware selection.
- LZ4 1.11.1 round-trip tests pass 36 userspace cases; in-kernel ZRAM path and sustained memory-pressure behavior remain unverified.
- The #237 manifests mark NTSYNC files/module missing. The earlier NTSYNC-complete statement is withdrawn.

### Diagnostic tooling updated
- `tools/synthink-device-audit.sh` now captures input-device wake attributes, IRQ wake flags, power wakeup counters, debugfs wakeup sources and Android Input/Power policy dumps.
- `tools/synthink-boot-diagnostic.sh` now snapshots `/proc/interrupts`, input devices, power state, wakeup counters, wakeup sources and input power attributes.
- `tools/synthink-stutter-sample.sh` now samples IRQ and wakeup-source state alongside CPU/GPU/memory/thermal telemetry.
- Added `.github/workflows/diagnostic-tools.yml` to syntax-check these read-only scripts without requiring a full kernel build. CI result pending.

### Next engineering gate
1. Collect before/after suspend snapshots from each panel variant using the updated read-only diagnostics. Compare touch input registration, gesture control state, IRQ wake flags/counters, wakeup_sources, Android Input/Power policy and dmesg.
2. Collect a matched scroll/app-launch sample with SurfaceFlinger frame timestamps, CPUFreq residency, KGSL/devfreq/bandwidth, PSI/vmstat, ZRAM mm_stat, thermal and power-supply telemetry.
3. Review the NVT compatible match and IRQ wake lifecycle without changing its driver; verify physical FT5452/FT8719 mapping and firmware provenance without flashing unverified firmware.
4. Preserve schedutil, CPU Input Boost disabled, stock thermal limits and no CPU/GPU overclock until data isolates a specific bottleneck.
5. Continue Magisk/BakaSU manager runtime tests, camera sensor capture, USB MTP/PTP/OTG transfer integrity, charging/PD, long idle and sustained thermal tests.
6. Keep standalone `Image.gz` deferred and do not merge PR #1 without explicit permission.


## Follow-up — stutter regression analysis from Actions #203 vs #237 (2026-12-17)

### New verified finding
Reviewing the actual job logs (not only the config summaries) shows #203 integrated and enabled the bounded SynThink CPU input boost (120 ms QoS floor, 30 ms debounce), generated a separate WALT CPUFreq governor from the pinned target's schedutil source, and explicitly selected the performance default governor. #237 instead retained the in-tree schedutil default and WALT scheduler support, but had no CPU input boost integration and no generated WALT CPUFreq governor. PSI and SCHED_HRTICK remained enabled in both.

The user reports very severe stuttering and delayed touch/app-launch response on the later candidate. This makes removal of the input QoS boost and the governor/default-policy change the first measurable non-touchscreen regression candidates. It does not establish causality. The performance governor may hide ramp latency while increasing sustained power/temperature and later throttling. Do not restore it as the daily default without an isolated A/B test.

### Build #237 verification
- Actions run 49836718807, commit 2ff78a7751f737e64aa0aa564e2a1a240c526465: both FTS and NVT CI jobs passed.
- The touchscreen source hash guard passed in both jobs. The matching read-only FTS or NVT audit ran; the other was skipped by matrix design.
- LZ4 1.11.1 userspace round-trip test passed 36 cases; kernel/DTB build and AnyKernel3 ZIP packaging passed.
- BakaSU manual-hook integration compiled; Magisk detection is not explicitly disabled by the installer.
- None of these CI checks establish device-side boot, frame pacing, root-manager behaviour, ZRAM runtime, thermal stability, camera operation, USB transfer integrity or charging behaviour.

### Required isolated experiments
1. Keep #237's schedutil configuration as the control.
2. Build a diagnostic-only profile changing only CPU_INPUT_BOOST to enabled, retaining the existing 120 ms / 30 ms bounds and all other settings.
3. If needed, separately test the default governor with input boost held constant. Capture temperature and frequency residency because performance can increase heat and throttle later.
4. Keep FTS/NVT source, firmware, DTS electrical setup, IRQ and DT2W paths unchanged. Do not transplant #203's earlier touchscreen, panel-hold or ESD edits.
5. Preserve the prior bootanimation fix. Do not change bootanimation assets, properties, services or related display paths.
6. Require same-ROM device traces and repeatable A/B improvement before claiming a fix.

### Status clarification
The current branch contains audit/diagnostic tooling and documentation, not the complete Linux kernel source tree. CI downloads the pinned source release and transforms it in a temporary runner workspace. LZ4 v1.11.1 is already integrated into that pipeline; actual kernel ZRAM operation still requires on-device verification. Magisk installer detection and BakaSU compilation are covered at source/build level, while Magisk/BakaSU/ReSukiSU runtime coexistence remains pending. Standalone Image.gz remains deferred.


### CI artifact inspection — build #237 FTS diagnostics (2026-12-17)

The uploaded diagnostics archive was inspected directly, including the generated `kernel.config`, build log, platform audit, FTS audit, LZ4 report and reproducibility manifest.

- The generated kernel config is preemptible (`CONFIG_PREEMPT=y`), WALT scheduler enabled, PSI enabled, HRTICK enabled, high-resolution timers enabled, `HZ=250`, and schedutil selected as the default CPUFreq governor.
- BFQ, mq-deadline and mq-kyber are enabled. ZRAM/zsmalloc, LZ4 compression/decompression, Qualcomm KGSL/Adreno devfreq, TSENS/QTI thermal controls, UFS, DWC3/Type-C, Qualcomm charging/fuel-gauge and IOMMU/interconnect options are enabled in the generated config.
- The build log confirms compilation of the Qualcomm `techpack/camera` source into its built-in archive. This is compile evidence only; camera sensor probe, preview, capture and flash still require device tests.
- The FTS source audit reports both FT5452 and FT8719 updater registration and the configured firmware payloads. This remains read-only evidence; do not alter FTS/NVT code or flash firmware based only on filename mapping.
- The LZ4 report confirms the pinned v1.11.1 userspace round-trip test and kernel callsite audit. It does not replace a live ZRAM stress test.
- Debug-related symbols such as `CONFIG_SCHEDSTATS=y`, `CONFIG_SCHED_DEBUG=y` and `CONFIG_SLUB_DEBUG=y` are enabled in #237. They are inherited config facts, not yet proven causes of jank; compare against the known-good kernel before disabling any of them.

### Exact config comparison correction

A direct symbol-by-symbol comparison of the #203 and #237 FTS `kernel.config` files found exactly six differing Kconfig symbols. Block scheduler selections (BFQ, mq-deadline and mq-kyber), preemption mode, HZ, ZRAM, GPU, thermal and the other audited platform symbols are the same. The relevant UI-latency candidates are therefore the default CPUFreq governor and the optional CPU input boost; the WALT CPUFreq governor was compiled in #203 but was not selected as its default. NTSYNC was present as a module in #203 and absent in #237, but it is not a likely explanation for general Android UI latency.

No code-level tuning is justified until the input-boost implementation's CPUFreq policy/hotplug lifetime is checked and a same-ROM A/B trace is available.


## Update — isolated CPU input latency and Adreno profiles (2026-12-17)

- Added the existing bounded CPU Input Boost integration to the build pipeline and enabled its Kconfig symbol for the current diagnostic candidate only. The default governor remains schedutil; the boost does not change governors or thermal ceilings.
- GPU profile selection is now guarded against malformed regex checks and verifies SDM845-v2 GPUCC rates, top OPP voltage-level/bus prerequisites and the 710 MHz VDD_GX_HIGH_L1 ceiling.
- 596 MHz and 710 MHz are the only current selectable GPU top profiles. 800 MHz is blocked because the public SDM845-v2 GPUCC source tops out at 710 MHz; no PLL/voltage table was changed.
- Corrected the flashable ZIP archive-check, report and artifact-upload paths so the selected GPU profile suffix is used consistently.
- Rebuilt the workflow file from the last syntax-valid commit after detecting malformed YAML in the attempted update. A new validator run and the four-way build matrix are now running.
- No FTS/NVT driver, firmware, IRQ, DT2W or bootanimation files were edited by this work.
