# SynThink stutter remediation tracker

Date: 2026-12-17
Scope: continue from Actions build #203 while preserving the user's already-fixed components.

## Immutable scope

The following are explicitly out of scope for edits:
- FTS touchscreen driver, firmware, DTS node, IRQ, suspend/resume and DT2W path.
- NVT touchscreen driver, firmware, DTS node, IRQ, suspend/resume and DT2W path.
- Existing bootanimation fix and all bootanimation assets, init services, properties and ROM-side configuration.
- Display/panel power sequencing or reset paths unless a separately demonstrated stutter cause requires a change and the user explicitly authorizes it.

Any future CI workflow must not apply patches to the FTS/NVT source or the bootanimation path. Read-only checks are allowed only if they do not rewrite those files. Preserve their hashes across every candidate build.

## Baseline and evidence

- Actions #203: run ID 49801762133; source commit b13acb2bfba06f4166d4494651bc38e3c5e12a2a. Both FTS and NVT jobs completed successfully and produced flashable ZIP artifacts. This is a CI build baseline, not proof of runtime smoothness.
- #203 job logs show the build explicitly selected CONFIG_CPU_FREQ_DEFAULT_GOV_PERFORMANCE=y. That is a high-priority configuration difference to keep in mind, but the log alone does not prove it caused the user's stutter.
- Actions #230: run ID 49830058982; source commit 04488b2646a120cb7633ce53021d18431700ed3d. Both build jobs passed. The generated config selected schedutil as default, retained CONFIG_SCHED_WALT=y, disabled CPU input boost, and retained ZRAM, KGSL and thermal support.
- Actions #237: run ID 49836718807; source commit 2ff78a7751f737e64aa0aa564e2a1a240c526465. Both build jobs passed with the same broad scheduler policy: schedutil default, WALT scheduler support, input boost disabled, ZRAM/KGSL/thermal paths enabled. The user then reported severe stutter/slow scrolling and touch response delay on the device.
- Therefore switching away from the #203 performance governor was not sufficient to eliminate the reported runtime stutter. Do not claim that governor selection alone is the root cause.
- CI success proves compilation and packaging only. It does not prove frame pacing, thermal stability, storage latency, memory pressure, or runtime behaviour on the user's ROM.

## Stutter-first investigation

Work from the #203 source/build baseline as the reference point. Keep all experiments isolated and change one non-touchscreen variable at a time.

1. Establish exact build provenance and compare only non-touchscreen/non-bootanimation changes between #203, #230 and #237.
2. Inspect scheduler and cpufreq integration for unintended runtime policy changes, including scheduler hooks, frequency QoS, CPU hotplug interactions and configuration defaults. Do not inject a new governor or enable input boost without device measurements.
3. Correlate frame-time/jank samples with CPU frequency residency, scheduler stats, PSI, memory reclaim, zRAM counters, block I/O latency, GPU frequency/busy state, thermal zones and throttling.
4. Audit KGSL/devfreq and display frame pacing without changing panel/FTS/NVT or bootanimation paths.
5. Audit UFS/block scheduler and memory pressure. Keep thermal safety paths enabled; do not bypass throttling.
6. Audit camera, USB/Type-C/charging and power supply components for regressions independently of the stutter experiment.
7. Only make a code/config change when a trace or source-level regression identifies a specific cause. Rebuild both required kernel variants and compare against the untouched reference.
8. Require on-device A/B measurements on the same ROM, workload, temperature range and installed app state before calling the stutter fix successful.

## Existing diagnostic tools

- `tools/synthink-stutter-sample.sh`: read-only periodic sampling of CPU/GPU frequency, memory, zRAM, thermal zones, PSI, SurfaceFlinger latency, scheduler stats, VM stats and IRQ/wakeup snapshots.
- `tools/synthink-device-audit.sh`: read-only system, CPU, GPU/display, memory, thermal/power, USB/camera and frame-pacing snapshot.
- `tools/synthink-boot-diagnostic.sh`: read-only boot, kernel log, memory, GPU, thermal and service snapshot.

These tools collect evidence; they do not themselves fix stuttering. Device-collected logs are required to attribute runtime stalls.

## Other component audit checklist

- Linux 5.4.302 boot/package compatibility with the already-confirmed Linux 4.9-based ROM.
- Magisk and BakaSU root installation, boot-time persistence, SELinux and module lifecycle.
- LZ4 v1.11.1 kernel ABI compatibility and actual zRAM runtime operation (userspace round-trip tests are not proof of kernel zRAM operation).
- KGSL/Adreno, devfreq and GPU frame pacing.
- Thermal sensors, CPU/GPU cooling and throttling.
- UFS/block I/O, filesystem, reclaim, PSI and zRAM.
- USB MTP/PTP/ADB/OTG, Type-C role negotiation, charging and fuel-gauge telemetry.
- Camera/media/V4L2 probe and capture paths.
- Reboot, recovery, cold boot, suspend/resume and long-run stability.

## Release gates

- Do not modify FTS, NVT or bootanimation.
- Do not promote #237 as a daily/stable build; the user reported runtime stutter.
- Do not label any candidate as boot-tested without device logs.
- Keep standalone Image.gz delivery deferred until the final stage.
- Do not merge PR #1 without explicit user approval.
- Record commit SHA, workflow run, artifact SHA-256, ROM fingerprint and device-side measurements for every candidate.


## Verified scheduler/input-policy regression candidates — 2026-12-17

A fresh comparison of the actual Actions job logs for #203 and #237 found a concrete configuration delta that was not visible from the high-level summary:

| Item | Build #203 | Build #237 |
|---|---|---|
| WALT scheduler | enabled | enabled |
| Separate WALT CPUFreq governor | compiled as optional, but not selected as default | not generated; pinned source has no standalone WALT governor |
| CPU input boost | integrated and enabled in .config | not integrated in current build pipeline; absent/disabled |
| Input boost policy | 120 ms QoS floor, 30 ms debounce | none |
| Default CPUFreq governor | performance | schedutil |
| PSI / SCHED_HRTICK | enabled | enabled |
| Block schedulers | BFQ, mq-deadline and mq-kyber enabled | same symbols enabled; all other generated Kconfig symbols match #203 |

This is a verified build-configuration difference, not proof of the stutter root cause. It gives two focused hypotheses: (1) removing the short input-triggered CPUFreq QoS vote may worsen immediate touch-to-CPU response; (2) changing the default governor from performance to schedutil may change ramp-up latency. The performance governor can also increase heat and later throttling, so it must not be blindly restored as the daily default.

### Controlled next experiments (non-touchscreen only)

1. Keep #237 as the reference candidate.
2. Prepare an isolated diagnostic profile that changes only CPU input boost from disabled to enabled, retaining schedutil, WALT scheduler, GPU/thermal policy, memory policy and all other settings. Keep the existing 120 ms / 30 ms implementation unchanged for the first experiment.
3. If that does not explain the regression, separately compare the #203 performance default against schedutil with input boost held constant. Record temperature and frequency residency; do not combine both changes in one test.
4. Do not copy #203's old FTS/NVT, DT2W, display panel-hold or ESD source transformations. They are outside the current permitted scope.
5. Do not call either experiment a fix until same-ROM device-side frame-time and input-latency data show repeatable improvement without thermal regressions.

### Verified #237 CI evidence

- Run ID: 49836718807; source commit: 2ff78a7751f737e64aa0aa564e2a1a240c526465.
- Both NVT and FTS jobs completed successfully. The read-only touchscreen source-hash verification passed in both jobs; the relevant controller-specific audit ran in its matching variant.
- Both flashable ZIP artifacts and both diagnostics artifacts were uploaded.
- This does not certify device boot, touch latency, smooth scrolling, suspend/resume, charging, camera or long-run stability.
- LZ4 v1.11.1 userspace round-trip test passed 36 cases and the kernel/DTB build passed. Actual kernel ZRAM compression/decompression and sustained memory-pressure behaviour remain untested on-device.
- BakaSU manual-hook integration compiled. AnyKernel3 no longer forces `NO_MAGISK_CHECK=1`, so Magisk patched-ramdisk detection is not explicitly disabled. Magisk and BakaSU/ReSukiSU runtime coexistence, root grants, SELinux and module lifecycle remain unverified.

### Current decision

Do not ship #237 as a smoothness fix or daily build. The next safe engineering step is the isolated input-boost diagnostic profile, not a broad scheduler/GPU/thermal tweak. FTS/NVT source and the previous bootanimation fix remain immutable. Standalone `Image.gz` remains deferred.


## Exact compiled-config diff: #203 versus #237

The FTS diagnostics ZIPs from both runs were downloaded and their generated `kernel.config` files compared symbol-by-symbol. The two generated configs differ in exactly six Kconfig symbols:

| Symbol | #203 | #237 |
|---|---:|---:|
| `CONFIG_CPU_FREQ_DEFAULT_GOV_PERFORMANCE` | y | n |
| `CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL` | n | y |
| `CONFIG_CPU_FREQ_DEFAULT_GOV_WALT` | n | unset |
| `CONFIG_CPU_FREQ_GOV_WALT` | y | unset |
| `CONFIG_CPU_INPUT_BOOST` | y | unset |
| `CONFIG_NTSYNC` | m | unset |

All other generated Kconfig symbols are identical between these two FTS artifacts. This substantially narrows the kernel-config regression search to CPUFreq default policy, the optional WALT governor and input boost; NTSYNC is a separate compatibility feature and is not a plausible explanation for ordinary Android UI scrolling/app-launch delay.

Important distinction: this is a generated-config comparison, not a full transformed-source equivalence check. #203's build pipeline also performed touchscreen and display source transformations that are intentionally excluded from any current restoration. Do not revert the whole #203 workflow or copy its panel/touch patches.

The next experiment should isolate one of the two relevant performance variables at a time. Do not change the daily profile based on config comparison alone.


## Active latency/GPU experiment — 2026-12-17

Repository implementation:
- Build workflow now stages the existing bounded SynThink CPU input-boost driver into the pinned Linux 5.4 source and enables `CONFIG_CPU_INPUT_BOOST=y` for this isolated experiment.
- Policy: 120 ms QoS minimum-frequency vote, 30 ms debounce; schedutil remains the selected default. No governor switch, thermal-limit bypass, GPU voltage change, memory tweak or touchscreen edit is bundled with this experiment.
- The generated-config audit now requires the input-boost symbol to be enabled. Build CI must compile both FTS and NVT matrix variants and both GPU profiles.
- GPU profiles remain 596 MHz (baseline) and 710 MHz (upper SDM845-v2 OPP). The profile script was rewritten with correctly escaped regex checks for the exact GPUCC clock table, OPP safety fields and voltage ceiling.
- 800 MHz is deliberately rejected. The public SDM845-v2 GPUCC source exposes rates up to 710 MHz and sets `VDD_GX_HIGH_L1` rate_max to 710 MHz. Do not add an 800 MHz OPP without validated PLL programming, regulator level/voltage data, thermal characterization and silicon stability evidence.
- Fixed AnyKernel3 output verification, report and upload paths to include the selected GPU profile suffix. The previous mismatch would have made packaging/upload validation target a filename that was not produced.
- Restored the build workflow from the last syntax-valid revision before applying these changes; the accidental malformed YAML state was not retained.

CI:
- Build run #244: 49873793592, four jobs (NVT/FTS × 596/710), running at time of this update.
- Workflow validation run #61: 49873793472, running at time of this update.
- FTS read-only audit run #48: 49873793606, running at time of this update.
- Latest branch head at documentation update: 1e7add33a42acd615425d2b0465ab3096f5a2eff.

Do not describe this experiment as a proven smoothness fix until the four builds pass and same-ROM device A/B measurements show lower touch-to-response latency, better frame-time consistency and no thermal regression. FTS/NVT and bootanimation remain protected. Standalone Image.gz remains deferred.


### Input event scope hardening

Before accepting the latency candidate, the input-boost handler was narrowed to attach only to devices exposing touchscreen absolute axes (ABS_MT_POSITION_X or ABS_X) or key events. It now rejects generic absolute sensor devices such as accelerometers/gyroscopes, preventing their periodic SYN_REPORT traffic from repeatedly requesting CPU boosts in the background. The integration script asserts these filters are present. This changes only the separate CPUFreq helper; FTS/NVT driver code and DT2W paths remain unchanged.

- Build #244 (run 49873793592) was already running before this filter commit and is useful as an initial compile check, but it contains the earlier broad input-device match.
- Build #245 (run 49874068318) was queued from the filtered driver commit. It is the candidate to evaluate after all CI jobs complete.


### Follow-up CI matrix with handler filter assertions

- Build #246 / run 49874078360 uses the input-boost integration-script guard that verifies touchscreen-axis/key filtering is present.
- Build #245 / run 49874068318 includes the filtered driver source.
- Build #244 / run 49873793592 is the first integration run and uses the pre-filter helper; it is not the preferred device-test candidate.
- All three runs are in progress as of this tracker update. Workflow syntax validation #61 and FTS read-only audit #48 have passed.
